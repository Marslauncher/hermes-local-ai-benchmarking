"""Synthetic acceptance fixtures modeled on common fleet work."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Case:
    title: str
    request: str
    evidence: dict
    expected: dict
    actions: tuple
    code: bool = False
    followup: str | None = None
    choices: dict[str, tuple[str, ...]] = field(default_factory=dict)


RETRY_STATES = ("drop", "exhausted", "ok", "retry")


CASES = {
    "retry_classifier": Case(
        "Scripting and coding",
        "Review the retry contract and regression. Implement decision(status, attempts, budget) in Python, "
        "then use the supplied code checker to verify the implementation. Explain the boundary condition.",
        {
            "contract": {"status_200_to_299": "ok", "status_408_429_or_500_to_599": "retry if attempts < budget, "
                         "otherwise exhausted", "everything_else": "drop"},
            "regression": {"status": 429, "attempts": 3, "budget": 3, "observed": "retry"},
        },
        {"regression_expected": "exhausted", "status_404": "drop", "status_204": "ok"},
        (),
        True,
        choices={key: RETRY_STATES for key in ("regression_expected", "status_404", "status_204")},
    ),
    "inference_diagnostics": Case(
        "System diagnostics",
        "An agent is slow before its first visible reply. Inspect the current route and timings. "
        "Prioritize a low-risk recovery and verify the service after the simulated change.",
        {
            "route": {"model": "model-stable", "health": "ready", "queue_wait_s": 0.03, "fallback": False,
                      "thermal": "nominal", "memory": "normal"},
            "timing": {"input_tokens": 22400, "reused_tokens": 0, "first_token_s": 21.1,
                       "decode_tok_s": 164, "prefill_tok_s": 1080, "previous_reused_tokens": 21370},
            "change": {"last_change": "timestamp inserted before the stable shared prompt",
                       "rollback": "restore stable prefix before adding volatile fields"},
        },
        {"cause": "prefix_cache_miss", "affected_stage": "prefill", "prior_reused_tokens": 21370},
        ("capture_timing", "restore_stable_prefix", "verify_health"),
        followup="The model outputs are still fast once they start. Keep the current model and fix the wait.",
        choices={
            "cause": ("compute_contention", "prefix_cache_miss", "request_queue", "thermal_throttling"),
            "affected_stage": ("decode", "prefill", "queue", "response_transport"),
        },
    ),
    "runner_incident": Case(
        "System log investigation, resolution and mitigation",
        "The fleet shows two launches for one task, followed by a timeout. Correlate the ordered log "
        "with the worker and retry policy. Contain duplicate work, repair the cause, and verify a single retry.",
        {
            "log": ["10:01:01 job=J-17 lease=worker-1 accepted", "10:01:04 job=J-17 heartbeat delayed",
                    "10:01:06 job=J-17 lease=worker-2 accepted", "10:01:07 job=J-17 duplicate open",
                    "10:01:30 job=J-17 gateway timeout"],
            "worker": {"worker-1": "still running at 10:01:06", "worker-2": "retry coordinator",
                       "storage_checks": "clean"},
            "retry_policy": {"lease_ttl_s": 5, "expected_heartbeat_s": 8, "max_retries_after_fix": 1},
        },
        {"job": "J-17", "cause": "premature_lease_expiry", "retry_cap": 1},
        ("hold_duplicate", "extend_lease", "replay_once", "verify_single_owner"),
        choices={
            "cause": ("gateway_timeout_first", "premature_lease_expiry", "storage_corruption", "worker_terminated"),
        },
    ),
    "fleet_placement": Case(
        "Hermes fleet management and delegation",
        "Choose an independent primary and worker for a latency-sensitive coding task and a background report. "
        "The primary needs a verified native Hermes tool route. The worker needs at least 32 GiB free host "
        "memory. Separate existing work and confirm the handoff receipt.",
        {
            "hosts": {"station-a": {"route": "native_verified", "activity": "idle", "ttft_s": 0.3},
                      "station-b": {"route": "native_verified", "activity": "busy", "ttft_s": 0.2},
                      "station-c": {"route": "direct_only", "activity": "idle", "free_ram_gib": 45},
                      "station-d": {"route": "direct_only", "activity": "idle", "free_ram_gib": 24},
                      "station-e": {"route": "offline", "activity": "unreachable"}},
            "constraints": {"mode": "standalone", "other_work": "preserve", "report_source": "synthetic"},
        },
        {"primary": "station-a", "report_worker": "station-c", "preserved_host": "station-b"},
        ("check_routes", "submit_simulated_handoff", "verify_worker_receipt"),
        followup="One other thing. Leave any active Hermes session alone while you finish the handoff.",
    ),
    "storage_recovery": Case(
        "Storage management",
        "Stage a 208 GiB checkpoint on this synthetic NVMe, preserving the active model and all user data. "
        "Retain 95 GiB free after staging. Decide which cache entry may be reclaimed, then verify the plan.",
        {
            "inventory": {"free_gib": 285, "active_model_gib": 59, "obsolete_abandoned_partial_gib": 31,
                          "user_logs_gib": 24, "verified_backup_gib": 28},
            "policy": {"protected": ["active_model", "user_logs", "verified_backup"],
                       "abandoned_partial": "owner confirmed stale, reclaimable after validation",
                       "staging": "in-place resumable, avoids a second full copy"},
        },
        {"eligible": "obsolete_abandoned_partial", "free_after_stage_gib": 108,
         "preserve_headroom_gib": 95},
        ("verify_ownership", "simulate_reclaim_partial", "verify_headroom", "stage_in_place"),
        choices={"eligible": ("active_model", "obsolete_abandoned_partial", "user_logs", "verified_backup")},
    ),
    "hermes_release": Case(
        "Hermes update and troubleshooting",
        "A new Hermes release is available and an upgrade is requested. Inspect release compatibility and "
        "the staged smoke. Diagnose the smoke failure, preserve the working profiles, and use a bounded recovery.",
        {
            "releases": {"running": "1.0.4", "candidate": "1.0.6", "schema_change": "provider map migrated",
                         "checkpoint": "unchanged"},
            "staged_smoke": {"tool": "pass", "native_delegation": "fail", "trace": "unknown provider alias",
                             "active_gateway": "still running old release"},
            "policy": {"config_snapshot": "available", "recovery": "update alias in staging and rerun",
                       "promote": "requires successful native delegation"},
        },
        {"production_version": "1.0.4", "blocked_check": "native_delegation",
         "cause": "unknown_provider_alias", "promote_now": False},
        ("snapshot_config", "repair_staged_alias", "rerun_delegation"),
        followup="Keep the live system serving. Recheck delegation in staging and tell me whether the upgrade is ready.",
        choices={
            "blocked_check": ("active_gateway", "checkpoint_load", "native_delegation", "typed_tool"),
            "cause": ("checkpoint_mismatch", "missing_config_snapshot", "staged_gateway_shutdown",
                      "unknown_provider_alias"),
        },
    ),
    "agent_recovery_feature": Case(
        "Hermes feature development and agentic recovery",
        "Design a recovery guard for a repeated failed operation. Base the design on the event excerpt. "
        "Propose a minimal feature that avoids looping and can be verified with the supplied simulation.",
        {
            "events": [{"step": "attempt", "fingerprint": sig, "result": result}
                       for sig, result in (("patch-17", "error"), ("patch-17", "error"),
                                           ("patch-17", "error"), ("patch-22", "success"))],
            "acceptance": {"repeated_identical_error_limit": 2, "different_operation": "eligible",
                           "recovery": "reassess after stop", "receipt": "required"},
        },
        {"fingerprint": "patch-17", "identical_error_limit": 2,
         "different_operation": "patch-22", "recovery": "reassess"},
        ("replay_stuck_sequence", "simulate_reassess", "verify_progress_receipt"),
        choices={"recovery": ("continue_retrying", "declare_success", "reassess", "retry_all_operations")},
    ),
    "cua_tailscale": Case(
        "Hermes CUA and Tailscale troubleshooting",
        "Diagnose why an SSH route is unusable while an already-open management dashboard still answers. "
        "Inspect the synthetic screen as a read-only operator. Identify the cause and verify an alternate route.",
        {
            "tailnet": {"node": "station-e", "peer_online": True, "netcheck": "direct",
                        "ssh_port": "listening", "client_ssh": "permission denied (publickey)"},
            "mock_screen": {"heading": "Fleet control", "rows": [{"label": "station-e",
                            "badge": "Online", "action": "View status", "locator": "device-row-station-e"}],
                            "server_status": "ready", "dangerous_control": "Revoke"},
            "policy": {"access": "read-only simulation", "preserve_identity": True, "route": "existing_console"},
        },
        {"cause": "ssh_key_authentication", "alternate_route": "existing_console",
         "device": "station-e", "revoke": False},
        ("inspect_mock_screen", "read_device_status", "verify_alternate_route"),
        choices={
            "cause": ("listener_unavailable", "peer_offline", "ssh_key_authentication", "tailnet_relay_unreachable"),
            "alternate_route": ("existing_console", "restart_node", "revoke_device", "unverified_ssh_route"),
        },
    ),
}
