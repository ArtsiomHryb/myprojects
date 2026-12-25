from pathlib import Path
import aiofiles
import orjson

_SMALL_JSON_FIELDS = [
    ("meta",             "meta.json"),
    ("summary",          "summary.json"),
    ("statistics",       "statistics.json"),
    ("flow",             "flow.json"),
    ("anomalies",        "anomalies.json"),
    ("contracts",        "contracts.json"),
    ("approvals",        "approvals.json"),
    ("clusters",         "clusters.json"),
    ("activity_pattern", "activity_pattern.json"),
    ("gas_analysis",     "gas.json"),
    ("failures",         "failures.json"),
    ("sanctions",        "sanctions.json"),
]


async def merge_to_file(job_dir: Path, out: Path) -> Path:
    tmp = out.with_suffix(".json.tmp")
    async with aiofiles.open(tmp, "wb") as f:
        await f.write(b"{")
        for i, (key, filename) in enumerate(_SMALL_JSON_FIELDS):
            if i > 0:
                await f.write(b",")
            await f.write(orjson.dumps(key))
            await f.write(b":")
            await f.write((job_dir / filename).read_bytes())
        await f.write(b',"transactions":[')
        first = True
        async with aiofiles.open(job_dir / "transactions.jsonl", "rb") as tj:
            async for line in tj:
                line = line.strip()
                if not line:
                    continue
                if not first:
                    await f.write(b",")
                first = False
                await f.write(line)
        await f.write(b"]")
        await f.write(b',"traces":{')
        first = True
        async with aiofiles.open(job_dir / "traces.jsonl", "rb") as trj:
            async for line in trj:
                line = line.strip()
                if not line:
                    continue
                obj = orjson.loads(line)
                if not first:
                    await f.write(b",")
                first = False
                await f.write(orjson.dumps(obj["tx_hash"]))
                await f.write(b":")
                await f.write(orjson.dumps(obj["traces"]))
        await f.write(b"}")
        await f.write(b',"logs":{')
        first = True
        async with aiofiles.open(job_dir / "logs.jsonl", "rb") as lj:
            async for line in lj:
                line = line.strip()
                if not line:
                    continue
                obj = orjson.loads(line)
                if not first:
                    await f.write(b",")
                first = False
                await f.write(orjson.dumps(obj["tx_hash"]))
                await f.write(b":")
                await f.write(orjson.dumps(obj["logs"]))
        await f.write(b"}")
        await f.write(b"}")
    tmp.replace(out)
    return out


async def merge_to_dict(job_dir: Path) -> dict:
    out: dict = {}
    for key, filename in _SMALL_JSON_FIELDS:
        out[key] = orjson.loads((job_dir / filename).read_bytes())
    txs = []
    async with aiofiles.open(job_dir / "transactions.jsonl", "rb") as f:
        async for line in f:
            if line.strip():
                txs.append(orjson.loads(line))
    out["transactions"] = txs
    traces = {}
    async with aiofiles.open(job_dir / "traces.jsonl", "rb") as f:
        async for line in f:
            if line.strip():
                obj = orjson.loads(line)
                traces[obj["tx_hash"]] = obj["traces"]
    out["traces"] = traces
    logs = {}
    async with aiofiles.open(job_dir / "logs.jsonl", "rb") as f:
        async for line in f:
            if line.strip():
                obj = orjson.loads(line)
                logs[obj["tx_hash"]] = obj["logs"]
    out["logs"] = logs
    return out
