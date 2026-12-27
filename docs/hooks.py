"""Put the examples on the website as files to download."""

import io
import zipfile
from pathlib import Path

from mkdocs.structure.files import File

ROOT = Path(__file__).parent.parent


def on_files(files, config):
    archive = io.BytesIO()

    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for path in [
            *sorted((ROOT / "examples").glob("*.py")),
            *sorted((ROOT / "data").glob("*.json")),
        ]:
            target.write(path, Path("compas_nest_examples") / path.relative_to(ROOT))

    for script in sorted((ROOT / "examples").glob("*.py")):
        files.append(File.generated(config, "files/" + script.name, abs_src_path=str(script)))

    files.append(
        File.generated(config, "files/compas_nest_examples.zip", content=archive.getvalue())
    )

    return files
