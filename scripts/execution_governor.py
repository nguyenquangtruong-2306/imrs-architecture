"""
Lab 6 (Mở rộng tùy chọn): Mô phỏng Execution Governor dạng máy trạng thái (State Machine)
với giới hạn MAX_GOVERNOR_LOOPS, MAX_TOKEN_BUDGET, phát hiện lặp lỗi và chuyển trạng thái
AWAITING_APPROVAL (HITL) / FAILED (chỉ dùng thư viện chuẩn Python).

Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm
Sinh viên: Nguyễn Quang Trường (MSSV: 29212730635)
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, List, Tuple


class TaskState(Enum):
    INIT = "INIT"
    RUNNING = "RUNNING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class AgentStep:
    tool_name: str
    args_key: str
    tokens_used: int
    requires_hitl: bool = False
    is_final: bool = False
    simulate_error: bool = False


@dataclass
class GovernorConfig:
    max_loops: int = 6
    max_token_budget: int = 8000
    max_consecutive_same_error: int = 2


@dataclass
class ExecutionResult:
    final_state: TaskState
    steps_executed: int
    total_tokens: int
    reason: str
    audit_trail: List[str] = field(default_factory=list)


class ExecutionGovernor:
    """Bộ kiểm soát thực thi xác định bọc ngoài OrchestratorAgent."""

    def __init__(self, config: GovernorConfig) -> None:
        self.config = config

    def run(self, planner: Callable[[int], AgentStep]) -> ExecutionResult:
        state = TaskState.INIT
        total_tokens = 0
        loops = 0
        last_error_sig: Tuple[str, str] = ("", "")
        same_error_count = 0
        audit: List[str] = []

        state = TaskState.RUNNING
        audit.append("STATE -> RUNNING")

        while state == TaskState.RUNNING:
            if loops >= self.config.max_loops:
                state = TaskState.FAILED
                msg = f"Vuot gioi han so buoc toi da (MAX_GOVERNOR_LOOPS={self.config.max_loops})."
                audit.append(f"STOP -> FAILED ({msg})")
                return ExecutionResult(state, loops, total_tokens, msg, audit)

            loops += 1
            step = planner(loops)
            total_tokens += step.tokens_used
            audit.append(
                f"Loop #{loops}: tool={step.tool_name}({step.args_key}), "
                f"tokens=+{step.tokens_used} (tong={total_tokens})"
            )

            if total_tokens > self.config.max_token_budget:
                state = TaskState.FAILED
                msg = (
                    f"Vuot ngan sach token ({total_tokens} > "
                    f"MAX_TOKEN_BUDGET={self.config.max_token_budget})."
                )
                audit.append(f"STOP -> FAILED ({msg})")
                return ExecutionResult(state, loops, total_tokens, msg, audit)

            if step.simulate_error:
                sig = (step.tool_name, step.args_key)
                if sig == last_error_sig:
                    same_error_count += 1
                else:
                    last_error_sig = sig
                    same_error_count = 1
                audit.append(
                    f"  WARN: Cong cu {step.tool_name} loi (lan lien tiep={same_error_count})"
                )
                if same_error_count >= self.config.max_consecutive_same_error:
                    state = TaskState.FAILED
                    msg = (
                        f"Ngat som do cong cu {step.tool_name} loi lap lai "
                        f"{same_error_count} lan lien tiep (tranh vong lap vo han)."
                    )
                    audit.append(f"STOP -> FAILED ({msg})")
                    return ExecutionResult(state, loops, total_tokens, msg, audit)
                continue

            same_error_count = 0
            last_error_sig = ("", "")

            if step.requires_hitl:
                state = TaskState.AWAITING_APPROVAL
                msg = (
                    f"Hanh dong ghi '{step.tool_name}' da chuyen sang hang doi cho bac si "
                    "xac nhan (Human-in-the-loop)."
                )
                audit.append(f"PAUSE -> AWAITING_APPROVAL ({msg})")
                return ExecutionResult(state, loops, total_tokens, msg, audit)

            if step.is_final:
                state = TaskState.COMPLETED
                msg = "Hoan tat yeu cau trong gioi han an toan."
                audit.append(f"DONE -> COMPLETED ({msg})")
                return ExecutionResult(state, loops, total_tokens, msg, audit)

        return ExecutionResult(state, loops, total_tokens, "Ket thuc khong xac dinh", audit)


def main() -> None:
    governor = ExecutionGovernor(
        GovernorConfig(max_loops=6, max_token_budget=8000, max_consecutive_same_error=2)
    )

    # Kich ban A: Luong binh thuong co buoc de xuat dat lich (dung o HITL)
    normal_plan = [
        AgentStep("SummaryAgent.rag_summary", "patient_X", tokens_used=1600),
        AgentStep("DrugInteractionAgent.check", "rx_list_X", tokens_used=900),
        AgentStep("SchedulingAgent.propose_visit", "patient_X:+14d", tokens_used=700, requires_hitl=True),
    ]

    # Kich ban B: Cong cu tuong tac thuoc loi lien tuc (REL-01)
    def broken_tool_plan(step_idx: int) -> AgentStep:
        if step_idx == 1:
            return AgentStep("SummaryAgent.rag_summary", "patient_X", tokens_used=1500)
        return AgentStep(
            "DrugInteractionAgent.check", "rx_list_X", tokens_used=1200, simulate_error=True
        )

    # Kich ban C: Cac buoc khac nhau nhung ton qua ngan sach token (COS-01)
    def token_overrun_plan(step_idx: int) -> AgentStep:
        return AgentStep(f"SummaryAgent.chunk_{step_idx}", f"doc_{step_idx}", tokens_used=2500)

    print("=== KIEM CHUNG EXECUTION GOVERNOR STATE MACHINE (IMRS - LAB 6) ===\n")

    scenarios = [
        ("Kich ban A: Luong hop le dung tai HITL", lambda i: normal_plan[i - 1]),
        ("Kich ban B: API cong cu loi lien tuc (REL-01)", broken_tool_plan),
        ("Kich ban C: Vuot ngan sach 8.000 token (COS-01)", token_overrun_plan),
    ]

    for title, fn in scenarios:
        print(f"--- {title} ---")
        res = governor.run(fn)
        for line in res.audit_trail:
            print(" ", line)
        print(
            f"  => Ket qua: state={res.final_state.value}, loops={res.steps_executed}, "
            f"tokens={res.total_tokens} | {res.reason}\n"
        )


if __name__ == "__main__":
    main()
