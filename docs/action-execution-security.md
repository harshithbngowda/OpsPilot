# Action Execution Security

- **Strict MVP Scope**: Only `restart_approved_service` on `django_app` (`opspilot-lab-django`) in `opspilot-lab` is permitted.
- **No Arbitrary Shell**: `remediation_executor.py` uses `subprocess.run(["docker", ...], shell=False, timeout=...)` with fixed argument arrays.
- **Docker Label Verification**: Before restarting, `docker inspect opspilot-lab-django` confirms `com.docker.compose.project == "opspilot-lab"` and `com.docker.compose.service == "django_app"`.
- **Privilege Note**: The backend process requires Docker CLI access to manage `opspilot-lab`. The Docker socket is never mounted or exposed to Ollama/LLM containers, and all control-plane services remain bound to `127.0.0.1`.
