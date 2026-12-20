import base64
import httpx
from .config import (
    ASSETS_DIR,
    GITHUB_ASSETS_BRANCH,
    GITHUB_ASSETS_REPO,
    GITHUB_TOKEN,
    PUBLIC_BASE_URL,
)


async def _ensure_github_branch(client: httpx.AsyncClient, headers: dict[str, str]) -> None:
    """Garante que a branch de assets exista no repositório, criando-a se necessário."""
    ref_url = f"https://api.github.com/repos/{GITHUB_ASSETS_REPO}/git/ref/heads/{GITHUB_ASSETS_BRANCH}"
    ref_resp = await client.get(ref_url, headers=headers)
    if ref_resp.status_code == 200:
        return

    repo_resp = await client.get(f"https://api.github.com/repos/{GITHUB_ASSETS_REPO}", headers=headers)
    repo_resp.raise_for_status()
    default_branch = repo_resp.json()["default_branch"]

    base_ref = await client.get(
        f"https://api.github.com/repos/{GITHUB_ASSETS_REPO}/git/ref/heads/{default_branch}",
        headers=headers,
    )
    base_ref.raise_for_status()
    base_sha = base_ref.json()["object"]["sha"]

    create_resp = await client.post(
        f"https://api.github.com/repos/{GITHUB_ASSETS_REPO}/git/refs",
        json={"ref": f"refs/heads/{GITHUB_ASSETS_BRANCH}", "sha": base_sha},
        headers=headers,
    )
    if create_resp.status_code not in (200, 201, 422):
        create_resp.raise_for_status()


async def host_compiled_asset(bucket: str, filename: str, content: bytes) -> str:
    """Hospeda o asset compilado via GitHub CDN (se configurado) ou em disco local."""
    if GITHUB_TOKEN and GITHUB_ASSETS_REPO:
        repo_path = f"{bucket}/{filename}"
        api_url = f"https://api.github.com/repos/{GITHUB_ASSETS_REPO}/contents/{repo_path}"
        headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            await _ensure_github_branch(client, headers)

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
                if put_resp.status_code != 422:
                    put_resp.raise_for_status()

        return (
            f"https://cdn.jsdelivr.net/gh/{GITHUB_ASSETS_REPO}@{GITHUB_ASSETS_BRANCH}/"
            f"{bucket}/{filename}"
        )

    target_path = ASSETS_DIR / bucket / filename
    if not target_path.exists():
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(content)
        except OSError as exc:
            raise RuntimeError(
                f"Não foi possível gravar o asset em '{target_path}'. "
                "Configure GITHUB_TOKEN + GITHUB_ASSETS_REPO ou um ASSETS_DIR gravável."
            ) from exc
    return f"{PUBLIC_BASE_URL}/assets/{bucket}/{filename}"
