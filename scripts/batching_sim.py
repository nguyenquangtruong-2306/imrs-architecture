"""
Lab 5 (Mở rộng tùy chọn): Mô phỏng Dynamic Batching bằng Python asyncio (chỉ thư viện chuẩn).
Sử dụng đồng hồ sự kiện rời rạc kết hợp asyncio.Queue để đo chính xác độ trễ ở mức 1 ms - 500 ms
mà không bị sai số bước nhảy timer ~15.6 ms của hệ điều hành Windows.

Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm
Sinh viên: Nguyễn Quang Trường (MSSV: 29212730635)
"""

import asyncio
import heapq
import random
import statistics
from typing import Dict, List, Tuple

# Thời gian GPU xử lý một lô theo giả định Lab 5 (nội suy tuyến tính cho lô trung gian)
GPU_TIME_MAP: Dict[int, float] = {
    1: 0.40,
    2: 0.47,
    3: 0.54,
    4: 0.60,
    5: 0.68,
    6: 0.75,
    7: 0.83,
    8: 0.90,
}


def gpu_batch_duration(batch_len: int) -> float:
    return GPU_TIME_MAP[min(max(batch_len, 1), 8)]


class VirtualClock:
    """Đồng hồ thời gian ảo chạy trên vòng lặp asyncio giúp mô phỏng chính xác từng mili-giây."""

    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self.now = 0.0
        self._seq = 0
        self._timers: List[Tuple[float, int, asyncio.Future]] = []

    def sleep(self, delay: float) -> asyncio.Future:
        fut = self.loop.create_future()
        self._seq += 1
        heapq.heappush(self._timers, (self.now + max(delay, 0.0), self._seq, fut))
        return fut

    async def drive(self, tasks: List[asyncio.Task]) -> None:
        while any(not t.done() for t in tasks):
            await asyncio.sleep(0)
            if all(t.done() for t in tasks):
                break
            while self._timers and self._timers[0][2].cancelled():
                heapq.heappop(self._timers)
            if not self._timers:
                await asyncio.sleep(0)
                continue
            target_time, _, fut = heapq.heappop(self._timers)
            self.now = target_time
            if not fut.done():
                fut.set_result(None)


async def run_simulation(
    max_batch_size: int,
    max_wait_ms: float,
    arrival_rate: float = 100.0 / 30.0,
    total_requests: int = 300,
    rag_overhead_s: float = 0.15,
    seed: int = 42,
) -> Tuple[float, float, float, float]:
    """Mô phỏng dòng yêu cầu Poisson (100 bác sĩ / 30s = 3.33 req/s) với Dynamic Batching."""
    rng = random.Random(seed)
    loop = asyncio.get_running_loop()
    clock = VirtualClock(loop)
    queue: asyncio.Queue = asyncio.Queue()
    latencies: List[float] = []
    batch_sizes: List[int] = []
    done_producing = False
    has_item = asyncio.Event()

    async def producer() -> None:
        nonlocal done_producing
        for _ in range(total_requests):
            inter_arrival = rng.expovariate(arrival_rate)
            await clock.sleep(inter_arrival)
            queue.put_nowait(clock.now)
            has_item.set()
        done_producing = True
        has_item.set()

    async def worker() -> None:
        max_wait_s = max_wait_ms / 1000.0
        while not (done_producing and queue.empty()):
            if queue.empty():
                has_item.clear()
                await has_item.wait()
                continue

            batch = [queue.get_nowait()]
            deadline = clock.now + max_wait_s

            # Chờ gom thêm yêu cầu trong cửa sổ MAX_WAIT_TIME (nếu chưa đủ lô)
            while len(batch) < max_batch_size:
                if not queue.empty():
                    batch.append(queue.get_nowait())
                    continue
                remaining = deadline - clock.now
                if remaining <= 1e-9 or done_producing:
                    break
                has_item.clear()
                timer = clock.sleep(remaining)
                wait_item = asyncio.create_task(has_item.wait())
                done_set, pending_set = await asyncio.wait(
                    {timer, wait_item}, return_when=asyncio.FIRST_COMPLETED
                )
                for p in pending_set:
                    p.cancel()
                if not queue.empty():
                    batch.append(queue.get_nowait())
                if timer in done_set:
                    break

            batch_sizes.append(len(batch))
            await clock.sleep(gpu_batch_duration(len(batch)))
            finish_time = clock.now
            for arrival_ts in batch:
                latencies.append((finish_time - arrival_ts) + rag_overhead_s)

    t_prod = asyncio.create_task(producer())
    t_work = asyncio.create_task(worker())
    await clock.drive([t_prod, t_work])
    await asyncio.gather(t_prod, t_work)

    latencies.sort()
    avg_lat = statistics.mean(latencies)
    p95_lat = latencies[int(0.95 * len(latencies)) - 1]
    avg_batch = statistics.mean(batch_sizes)
    throughput = len(latencies) / clock.now
    return avg_lat, p95_lat, avg_batch, throughput


async def main() -> None:
    scenarios = [
        ("Lo 1 (khong gom lo)", 1, 0),
        ("Lo 4, MAX_WAIT=1ms", 4, 1),
        ("Lo 4, MAX_WAIT=50ms (Chon)", 4, 50),
        ("Lo 4, MAX_WAIT=500ms", 4, 500),
        ("Lo 8, MAX_WAIT=50ms", 8, 50),
        ("Lo 8, MAX_WAIT=500ms", 8, 500),
    ]

    print("=== MO PHONG DYNAMIC BATCHING BANG PYTHON ASYNCIO (IMRS - LAB 5) ===")
    print("Tai den Poisson: 100 bac si / 30s = 3.33 req/s | 300 yeu cau (~90s cao diem)\n")
    print(
        f"{'Kich ban':<28} | {'Avg Lat (s)':>11} | {'p95 Lat (s)':>11} | "
        f"{'Avg Batch':>9} | {'Throughput':>10}"
    )
    print("-" * 82)

    for label, b_size, wait_ms in scenarios:
        avg_lat, p95_lat, avg_batch, tput = await run_simulation(b_size, wait_ms)
        print(
            f"{label:<28} | {avg_lat:>11.2f} | {p95_lat:>11.2f} | "
            f"{avg_batch:>9.2f} | {tput:>8.2f}/s"
        )


if __name__ == "__main__":
    asyncio.run(main())
