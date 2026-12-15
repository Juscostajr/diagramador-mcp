import base64
import httpx
from .config import (
    ASSETS_DIR,
    GITHUB_ASSETS_BRANCH,
    GITHUB_ASSETS_REPO,
    GITHUB_TOKEN,
    PUBLIC_BASE_URL,
)


async def host_compiled_asset(bucket: str, filename: str, content: bytes) -> str:
    """Hospeda o asset compilado via GitHub CDN (se configurado) ou em disco local."""
    if GITHUB_TOKEN and GITHUB_ASSETS_REPO:
        repo_path = f"{bucket}/{filename}"
        api_url = f"[https://api.github.com/repos/](https://api.github.com/repos/){GITHUB_ASSETS_REPO}/contents/{repo_path}"
        headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            check = await client.get(
                api_url,
                params={"ref": GITHUB_ASSETS_BRANCH},
                headers=headers,
            )
            if check.status_code != 200:
                payload = {
                    "message": f"chore(assets): publish {repo_path}",
                    "content": base64.b64encode(content).decode("ascii"),
                    "branch": GITHUB_ASSETS_BRANCH,
                }
                put_resp = await client.put(api_url, json=payload, headers=headers)
                put_resp.raise_for_status()

        return (
            f"[https://cdn.jsdelivr.net/gh/](https://cdn.jsdelivr.net/gh/){GITHUB_ASSETS_REPO}@{GITHUB_ASSETS_BRANCH}/"
            f"{bucket}/{filename}"
        )

    target_path = ASSETS_DIR / bucket / filename
    if not target_path.exists():
        target_path.write_bytes(content)
    return f"{PUBLIC_BASE_URL}/assets/{bucket}/{filename}"
