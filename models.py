import json
import pathlib
import subprocess
import sys

names = dict(olmocr="olmOCR-2-7B-1025-4bit", paddle="PaddleOCR-VL-1.5-8bit")
if __name__ == "__main__":
    for k in sys.argv[1:] or names:
        repo = "mlx-community/" + names[k]
        path = pathlib.Path("results/models") / k
        path.mkdir(parents=True, exist_ok=True)
        meta = pathlib.Path(k + ".json")
        curl = ["curl", "-fsSL", "--retry", "3", "--proto", "=https"]
        if not meta.exists():
            data = json.loads(
                subprocess.check_output(
                    curl + ["https://huggingface.co/api/models/" + repo + "?blobs=true"]
                )
            )
            meta.write_text(
                json.dumps(
                    dict(
                        repo=repo,
                        revision=data["sha"],
                        license=data.get("cardData", {}).get("license"),
                        files={
                            f["rfilename"]: f["size"]
                            for f in data["siblings"]
                            if "/" not in f["rfilename"]
                            and f["rfilename"].endswith(
                                (".json", ".txt", ".jinja", ".safetensors", ".model")
                            )
                        },
                    ),
                    indent=2,
                )
            )
        m = json.loads(meta.read_text())
        for f, size in m["files"].items():
            dest = path / f
            if dest.exists() and dest.stat().st_size == size:
                continue
            print(k, f, size, flush=True)
            subprocess.run(
                curl
                + [
                    "https://huggingface.co/"
                    + repo
                    + "/resolve/"
                    + m["revision"]
                    + "/"
                    + f,
                    "-o",
                    str(dest),
                ],
                check=True,
            )
            assert dest.stat().st_size == size
