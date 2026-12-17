from pathlib import Path
import shutil


def create_client_zip(client_output_dir: Path):
    delivery_dir = client_output_dir / "delivery"
    delivery_dir.mkdir(parents=True, exist_ok=True)
    zip_base = delivery_dir / client_output_dir.name
    archive = shutil.make_archive(
        str(zip_base),
        "zip",
        root_dir=client_output_dir,
        base_dir="monthly"
    )
    # Add annual reports and validation issues to the same archive.
    import zipfile
    with zipfile.ZipFile(archive, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        for folder in ["annual"]:
            target = client_output_dir / folder
            if target.exists():
                for file in target.rglob("*"):
                    if file.is_file():
                        zf.write(file, file.relative_to(client_output_dir))
        issues = client_output_dir / "validation_issues.xlsx"
        if issues.exists():
            zf.write(issues, issues.relative_to(client_output_dir))
    return Path(archive)
