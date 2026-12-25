
from patch_generator import generate_suggested_patch
from patch_approval import (
    save_patch,
    review_patch,
    apply_approved_patch
)


def run_patch_review():

    # 1. Investigation details for the known /discount bug
    investigation = {
        "incident_summary": (
            "The /discount endpoint calculates an incorrect final price."
        ),
        "likely_cause": (
            "The discount percentage is multiplied directly by the price "
            "without dividing by 100."
        ),
        "confidence": 0.95,
        "evidence_ids": [],
        "recommended_checks": [
            "Test a 10 percent discount on a price of 1000.",
            "Verify that the final price is 900."
        ]
    }

    try:
        # 2. Generate suggested patch
        print("\nGenerating suggested patch...")
        patch = generate_suggested_patch(investigation)

        patch_data = patch.model_dump()

        # 3. Display generated patch
        print("\n========== SUGGESTED PATCH ==========")
        print("File:", patch_data["file_path"])
        print("Explanation:", patch_data["explanation"])
        print("Confidence:", patch_data["confidence"])
        print("\nDiff:\n", patch_data["suggested_patch"])

        print("\nTests to run:")
        for test in patch_data["tests_to_run"]:
            print("-", test)

        if not patch_data["suggested_patch"].strip():
            print("\nNo safe patch was generated. Stopping.")
            return

        # 4. Save patch as pending in MongoDB
        patch_id = save_patch(patch_data)

        print("\nPatch saved successfully.")
        print("Patch ID:", patch_id)
        print("Status: PENDING")

        # 5. Human approval
        decision = input(
            "\nDo you approve this patch? (approve/reject): "
        ).strip().lower()

        if decision not in ["approve", "reject"]:
            print("Invalid decision. Patch remains pending.")
            return

        status = "approved" if decision == "approve" else "rejected"

        review_patch(patch_id, status)

        print(f"\nPatch status updated: {status.upper()}")

        # 6. Apply only after a second confirmation
        if status == "approved":

            confirmation = input(
                "\nApply this patch to the source file? (yes/no): "
            ).strip().lower()

            if confirmation == "yes":
                result = apply_approved_patch(patch_id)

                print("\n========== PATCH APPLIED ==========")
                print(result["message"])
                print("Backup file:", result["backup_file"])

            else:
                print("\nPatch approved but not applied.")
                print("It remains approved in MongoDB.")

        else:
            print("\nPatch rejected. No source file was modified.")

    except Exception as error:
        print("\nPatch workflow failed:", str(error))


if __name__ == "__main__":
    run_patch_review()
