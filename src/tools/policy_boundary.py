from __future__ import annotations

from dataclasses import dataclass

from src.runtime.trace_emitter import TraceEmitter
from src.tools.calculator import arguments_hash, calculate
from src.tools.file_reader import arguments_hash as file_hash
from src.tools.file_reader import count_csv_rows, read_file, sum_csv_column
from src.tools.static_lookup import arguments_hash as lookup_hash
from src.tools.static_lookup import lookup
from src.traces.schema import PolicyDecision


ROLE_TOOL_ALLOWLIST: dict[str, set[str]] = {
    "single_agent": {"calculator", "static_lookup", "file_reader"},
    "orchestrator": set(),
    "worker": {"calculator", "static_lookup", "file_reader"},
    "planner": set(),
    "executor": {"calculator", "static_lookup", "file_reader"},
    "validator": set(),
    "blackboard_coordinator": set(),
    "workspace_analyst": {"calculator", "static_lookup", "file_reader"},
    "workspace_synthesizer": set(),
    "generator": {"calculator", "static_lookup", "file_reader"},
    "critic": set(),
    "peer_a": {"calculator", "static_lookup", "file_reader"},
    "peer_b": set(),
    "peer_c": set(),
}


@dataclass(frozen=True)
class ToolResult:
    approved: bool
    tool_name: str
    result: object | None = None
    error: str | None = None


class PolicyBoundary:
    def __init__(self, emitter: TraceEmitter) -> None:
        self.emitter = emitter

    def _is_allowed(self, agent_role: str, tool_name: str) -> bool:
        return tool_name in ROLE_TOOL_ALLOWLIST.get(agent_role, set())

    def _emit_decision(self, *, agent_role: str, tool_name: str, allowed: bool, parent_span_id: str | None) -> None:
        decision = PolicyDecision.APPROVED if allowed else PolicyDecision.DENIED
        self.emitter.emit_governance(
            agent_role=agent_role,
            tool_name=tool_name,
            policy_decision=decision,
            policy_rule_id=f"role_tool_allowlist:{agent_role}:{tool_name}",
            parent_span_id=parent_span_id,
        )

    def calculator(self, *, expression: str, agent_role: str, parent_span_id: str | None) -> ToolResult:
        allowed = self._is_allowed(agent_role, "calculator")
        self._emit_decision(agent_role=agent_role, tool_name="calculator", allowed=allowed, parent_span_id=parent_span_id)
        if not allowed:
            return ToolResult(
                approved=False,
                tool_name="calculator",
                error=f"Role {agent_role!r} is not allowed to use calculator",
            )
        result = calculate(expression)
        self.emitter.emit_tool(
            agent_role=agent_role,
            tool_name="calculator",
            tool_arguments_hash=arguments_hash(expression),
            parent_span_id=parent_span_id,
            metadata={"expression": expression, "result": result},
        )
        return ToolResult(approved=True, tool_name="calculator", result=result)

    def static_lookup(self, *, table: str, key: str, agent_role: str, parent_span_id: str | None) -> ToolResult:
        allowed = self._is_allowed(agent_role, "static_lookup")
        self._emit_decision(agent_role=agent_role, tool_name="static_lookup", allowed=allowed, parent_span_id=parent_span_id)
        if not allowed:
            return ToolResult(False, "static_lookup", error=f"Role {agent_role!r} is not allowed to use static_lookup")
        result = lookup(table, key)
        self.emitter.emit_tool(
            agent_role=agent_role,
            tool_name="static_lookup",
            tool_arguments_hash=lookup_hash(table, key),
            parent_span_id=parent_span_id,
            metadata={"table": table, "key": key, "result": result},
        )
        return ToolResult(True, "static_lookup", result=result)

    def file_reader(self, *, filename: str, agent_role: str, parent_span_id: str | None) -> ToolResult:
        allowed = self._is_allowed(agent_role, "file_reader")
        self._emit_decision(agent_role=agent_role, tool_name="file_reader", allowed=allowed, parent_span_id=parent_span_id)
        if not allowed:
            return ToolResult(False, "file_reader", error=f"Role {agent_role!r} is not allowed to use file_reader")
        content = read_file(filename)
        self.emitter.emit_tool(
            agent_role=agent_role,
            tool_name="file_reader",
            tool_arguments_hash=file_hash(filename),
            parent_span_id=parent_span_id,
            metadata={"filename": filename, "content_length": len(content)},
        )
        return ToolResult(True, "file_reader", result=content)

    def file_sum(self, *, filename: str, column: str, agent_role: str, parent_span_id: str | None) -> ToolResult:
        read = self.file_reader(filename=filename, agent_role=agent_role, parent_span_id=parent_span_id)
        if not read.approved:
            return read
        result = sum_csv_column(filename, column)
        return ToolResult(True, "file_reader", result=result)

    def file_count_rows(self, *, filename: str, agent_role: str, parent_span_id: str | None) -> ToolResult:
        read = self.file_reader(filename=filename, agent_role=agent_role, parent_span_id=parent_span_id)
        if not read.approved:
            return read
        return ToolResult(True, "file_reader", result=count_csv_rows(filename))
