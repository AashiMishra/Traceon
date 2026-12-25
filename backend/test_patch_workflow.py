
from patch_approval import save_patch, review_patch

test_patch = {
    "file_path": "test-application/main.py",
    "explanation": "Fix missing percentage conversion.",
    "suggested_patch": (
        "--- a/test-application/main.py\n"
        "+++ b/test-application/main.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-discount = price * discount_percent\n"
        "+discount = price * discount_percent / 100\n"
    ),
    "tests_to_run": [
        "Test price=1000 and discount_percent=10."
    ],
    "confidence": 0.95
}

patch_id = save_patch(test_patch)

print("\nPatch created:", patch_id)

print("\nTesting rejection workflow...")

review_patch(patch_id, "rejected")

print("Patch rejected successfully.")
