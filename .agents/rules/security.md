---
trigger: always_on
---
# OpsPilot Security Rules

1. **No Unrestricted Shell**: Agents and MCP tools must never expose `bash`, `sh`, `powershell`, or arbitrary command execution.
2. **Subprocess Safety**: All Docker/CLI invocations in the MCP server or backend must use `subprocess.run([...], shell=False, timeout=...)` with validated allow-listed arguments.
3. **Human-in-the-Loop Writes**: Every state-modifying infrastructure action must pause at a LangGraph human-approval checkpoint, receive a validated approval token/record from the backend, and be independently re-validated by the MCP server before execution.
4. **Scope Isolation**: Infrastructure tools may only inspect or act on containers belonging to the OpsPilot lab compose project (`opspilot-lab`).
5. **No Secrets in Code/Logs**: Use `.env` (gitignored) and `.env.example` for configuration. Never log passwords, tokens, or connection strings with credentials.
