
from pathlib import Path
from datetime import datetime, timezone
import subprocess

from database import database


patch_collection = database["suggested_patches"]

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def save_patch(patch_result):

    if hasattr(patch_result, "model_dump"):
        patch_result = patch_result.model_dump()

    document = {
        "file_path": patch_result["file_path"],
        "explanation": patch_result["explanation"],
        "suggested_patch": patch_result["suggested_patch"],
        "tests_to_run": patch_result["tests_to_run"],
        "confidence": patch_result["confidence"],
        "status": "pending",
        "created_at": datetime.now(timezone.utc),
        "reviewed_at": None
    }

    result = patch_collection.insert_one(document)

    print("Patch saved with ID:", result.inserted_id)

    return str(result.inserted_id)


def review_patch(patch_id, decision):

    from bson import ObjectId

    if decision not in ["approved", "rejected"]:
        raise ValueError("Decision must be approved or rejected.")

    patch = patch_collection.find_one({
        "_id": ObjectId(patch_id)
    })

    if not patch:
        raise ValueError("Patch not found.")

    if patch["status"] != "pending":
        raise ValueError("Patch has already been reviewed.")

    patch_collection.update_one(
        {"_id": ObjectId(patch_id)},
        {
            "$set": {
                "status": decision,
                "reviewed_at": datetime.now(timezone.utc)
            }
        }
    )

    return patch


def apply_approved_patch(patch_id):

    from bson import ObjectId

    patch = patch_collection.find_one({
        "_id": ObjectId(patch_id)
    })

    if not patch:
        raise ValueError("Patch not found.")

    if patch["status"] != "approved":
        raise PermissionError(
            "Only approved patches can be applied."
        )

    diff = patch["suggested_patch"]

    if not diff.strip():
        raise ValueError("Patch is empty.")

    relative_path = Path(patch["file_path"])
    target_file = (PROJECT_ROOT / relative_path).resolve()

    if not target_file.is_relative_to(PROJECT_ROOT):
        raise ValueError("Invalid target path.")

    if not target_file.is_file():
        raise FileNotFoundError(str(target_file))

    # Check patch format and applicability without modifying files.
    check = subprocess.run(
        ["git", "apply", "--check", "-"],
        input=diff,
        text=True,
        cwd=PROJECT_ROOT,
        capture_output=True
    )

    if check.returncode != 0:
        raise RuntimeError(
            "Patch cannot be applied:\n" + check.stderr
        )

    # Create backup before applying.
    backup_file = target_file.with_suffix(
        target_file.suffix + ".traceon-backup"
    )

    backup_file.write_bytes(target_file.read_bytes())

    apply_result = subprocess.run(
        ["git", "apply", "-"],
        input=diff,
        text=True,
        cwd=PROJECT_ROOT,
        capture_output=True
    )

    if apply_result.returncode != 0:
        raise RuntimeError(
            "Patch application failed:\n" + apply_result.stderr
        )

    patch_collection.update_one(
        {"_id": ObjectId(patch_id)},
        {
            "$set": {
                "status": "applied",
                "applied_at": datetime.now(timezone.utc)
            }
        }
    )

    return {
        "message": "Approved patch applied successfully.",
        "backup_file": str(backup_file)
    }
