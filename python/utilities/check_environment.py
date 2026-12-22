"""Report what this machine can run. Standard library only, changes nothing.

Run: python3 python/utilities/check_environment.py
"""
import platform
import shutil
import subprocess
import sys

TOOLS = {
    "git": ["git", "--version"],
    "docker": ["docker", "--version"],
    "docker engine running": ["docker", "info", "--format", "{{.ServerVersion}}"],
    "sqlcmd": ["sqlcmd", "--version"],
    "azure cli": ["az", "version", "--query", '"azure-cli"', "-o", "tsv"],
}


def probe(cmd):
    """Return the first output line of cmd, or None if missing or failing."""
    if shutil.which(cmd[0]) is None:
        return None
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = done.stdout.strip().splitlines()
    return lines[0] if done.returncode == 0 and lines else None


def describe_platform(system, machine):
    """Explain what the OS and CPU mean for the Windows-only parts."""
    if system == "Darwin" and machine == "arm64":
        return ("Apple Silicon Mac: SQL Server only under unsupported emulation; "
                "SSIS, self-hosted IR and Power BI Desktop need Windows.")
    if system == "Darwin":
        return "Intel Mac: SQL Server runs in Docker; Windows tools need Windows."
    if system == "Windows":
        return f"Windows ({machine}): confirm it is x64 for SSIS."
    return f"{system} ({machine}): Windows-only tools are not available."


def main():
    system, machine = platform.system(), platform.machine()
    print(f"OS: {system} {platform.release()} | CPU: {machine}")
    print(describe_platform(system, machine))
    ok = sys.version_info >= (3, 10)
    print(f"python: {platform.python_version()} ({'ok' if ok else 'need 3.10+'})")
    for name, cmd in TOOLS.items():
        print(f"{name}: {probe(cmd) or 'NOT AVAILABLE'}")


if __name__ == "__main__":
    main()
