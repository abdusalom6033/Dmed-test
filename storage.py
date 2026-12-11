"""Progress va quiz holatini saqlash.
Vercel'da: Upstash Redis (REST). Lokal (kalitlar yo'q): xotirada."""
import json
import os

import aiohttp

URL = os.getenv("UPSTASH_REDIS_REST_URL") or os.getenv("KV_REST_API_URL")
TOKEN = os.getenv("UPSTASH_REDIS_REST_TOKEN") or os.getenv("KV_REST_API_TOKEN")

_mem_sets: dict[str, set] = {}
_mem_vals: dict[str, str] = {}


async def _cmd(*args):
    async with aiohttp.ClientSession() as s:
        async with s.post(URL, json=list(args), headers={"Authorization": f"Bearer {TOKEN}"}) as r:
            data = await r.json()
            if "error" in data:
                raise RuntimeError(data["error"])
            return data["result"]


async def memorized(uid: int, punkt: int) -> set[int]:
    key = f"memo:{uid}:{punkt}"
    if not URL:
        return set(_mem_sets.get(key, set()))
    return {int(x) for x in await _cmd("SMEMBERS", key)}


async def mark(uid: int, punkt: int, q: int):
    key = f"memo:{uid}:{punkt}"
    if not URL:
        _mem_sets.setdefault(key, set()).add(q)
    else:
        await _cmd("SADD", key, q)


async def get_quiz(uid: int):
    if not URL:
        v = _mem_vals.get(f"quiz:{uid}")
    else:
        v = await _cmd("GET", f"quiz:{uid}")
    return json.loads(v) if v else None


async def set_quiz(uid: int, state: dict):
    v = json.dumps(state)
    if not URL:
        _mem_vals[f"quiz:{uid}"] = v
    else:
        await _cmd("SET", f"quiz:{uid}", v, "EX", 86400)
