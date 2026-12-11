"""Harbor agent adapter for the routed harness. Own code; subclasses Harbor's Pi adapter
(harbor.agents.installed.pi.Pi, Harbor 0.28.0) without copying it.

Changes to Harbor's Pi adapter, and only these:
1. install(): retries Harbor's own Pi install up to 3 times inside the same container, removing a
   half-cloned ~/.nvm between tries (the nvm git clone was cut off in 2 of 4 runs on 11 Dec).
2. configure(): uploads ../router/ into the container at /tmp/routed-harness/router and writes
   Pi's global settings with longer retry backoff for rate limits (Pi's default is 2s, 4s, 8s;
   free tiers ask for ~60s).
3. build_cli_flags(): appends `--extension /tmp/routed-harness/router/index.ts` (every config) and,
   when the agent env ROUTER_CONFIG is D or E, `--extension .../route.ts` (routing). Harbor inserts
   this string into Pi's start command (pi.py run()).

Used with:  harbor run ... -a harness.routed_pi:RoutedPi   (PYTHONPATH must include the repo root)
"""
import json
import shlex
from pathlib import Path, PurePosixPath

from harbor.agents.installed.base import NonZeroAgentExitCodeError
from harbor.agents.installed.pi import Pi

REPO = Path(__file__).resolve().parent.parent
PLUGIN_DIR = REPO / "router"
REMOTE_DIR = PurePosixPath("/tmp/routed-harness/router")
UPLOAD_SUFFIXES = {".ts", ".js", ".json", ".yaml", ".yml"}
PI_SETTINGS = {
    "retry": {
        "enabled": True,
        "maxRetries": 6,
        "baseDelayMs": 10000,
        "provider": {"maxRetryDelayMs": 120000},
    }
}


class RoutedPi(Pi):
    async def install(self, environment):
        last_error = None
        for attempt in range(1, 4):
            try:
                return await super().install(environment)
            except NonZeroAgentExitCodeError as exc:
                last_error = exc
                self.logger.warning(f"Pi install attempt {attempt}/3 failed; removing ~/.nvm and retrying")
                await self.exec_as_agent(environment, command='rm -rf "$HOME/.nvm"')
        raise last_error

    async def configure(self, environment):
        await super().configure(environment)
        files = [
            p for p in sorted(PLUGIN_DIR.rglob("*"))
            if p.is_file() and p.suffix in UPLOAD_SUFFIXES and "test" not in p.relative_to(PLUGIN_DIR).parts
        ]
        if not files:
            raise RuntimeError(f"No plugin files found in {PLUGIN_DIR}")
        remote_dirs = sorted({str((REMOTE_DIR / f.relative_to(PLUGIN_DIR)).parent) for f in files})
        await self.exec_as_agent(environment, command="mkdir -p " + " ".join(shlex.quote(d) for d in remote_dirs))
        for f in files:
            await self._upload_agent_owned_file(environment, f, (REMOTE_DIR / f.relative_to(PLUGIN_DIR)).as_posix())
        settings = shlex.quote(json.dumps(PI_SETTINGS))
        await self.exec_as_agent(
            environment,
            command=f'mkdir -p "$HOME/.pi/agent" && printf "%s" {settings} > "$HOME/.pi/agent/settings.json"',
        )

    def build_cli_flags(self) -> str:
        flags = super().build_cli_flags()
        files = ["index.ts"]
        if (self._get_env("ROUTER_CONFIG") or "") in {"D", "E"}:
            files.append("route.ts")
        extensions = " ".join(f"--extension {shlex.quote((REMOTE_DIR / f).as_posix())}" for f in files)
        return f"{flags} {extensions}".strip()
