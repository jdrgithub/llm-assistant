import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path("opportunities")
DATA_DIR.mkdir(exist_ok=True)


def prompt(question, optional=False, default=None):
    while True:
        val = input(f"{question}{' (optional)' if optional else ''}: ").strip()
        if val or optional:
            return val if val else default


# Define a function named `prompt_choice` that displays a list of choices to the user and prompts them to pick one.
def prompt_choice(prompt_text, choices, default_choice_index=None):
    """
    Displays:
      list of choices to the user
      lets them select by number
      and returns the selected option.

    If:
      Enter is pressed with no input,
      and a default index is provided
      the default option is returned.
    
    Parameters:
        prompt_text (str): The question or instruction to show before the choices.
        choices (List[str]): The list of choices to present.
        default_choice_index (int): The zero-based index of the default choice, or None.
    """
    
    # Print the question or prompt
    print(f"\n{prompt_text}")

    # Loop through choices using 0-based index for logic, but display 1-based numbers
    for zero_index, choice_text in enumerate(choices):
        # Convert 0-based index to 1-based number for human-friendly display
        displayed_number = zero_index + 1

        # Determine whether this choice is the default
        is_default_choice = (default_choice_index == zero_index)

        # Add " (default)" to the label if this is the default
        label_suffix = " (default)" if is_default_choice else ""

        # Print the full line for this choice
        print(f"{displayed_number}. {choice_text}{label_suffix}")

    # Loop until valid user input is received
    while True:
        user_input = input("Choose a number: ").strip()

        # If user presses Enter without typing anything AND a default is allowed
        if not user_input and default_choice_index is not None:
            return choices[default_choice_index]

        # If user entered a valid number in the range of displayed choices
        if user_input.isdigit():
            selected_number = int(user_input)

            if 1 <= selected_number <= len(choices):
                # Convert 1-based selection back to 0-based index
                selected_index = selected_number - 1
                return choices[selected_index]

        # If we reach here, input was invalid — try again
        print("Invalid selection. Please enter a number from the list.")


    # Enter an infinite loop until the user makes a valid selection
    while True:
        # Prompt the user for input
        sel = input("Choose a number: ").strip()

        # If the input is empty AND a default index was given, return the default choice
        if not sel and default_choice_index is not None:
            return choices[default_choice_index]

        # If the input is a number and is in the valid range of choice indices
        if sel.isdigit() and 1 <= int(sel) <= len(choices):
            # Convert the 1-based input to a 0-based index and return the selected option
            return choices[int(sel) - 1]

        # If we reach this point, input was invalid — give feedback and loop again
        print("Invalid selection. Please enter a valid number.")


def load_existing_opportunities():
    files = list(DATA_DIR.glob("*.json"))
    return sorted(files)


def select_existing_opportunity():
    files = load_existing_opportunities()
    if not files:
        print("No existing opportunities found.")
        return None
    print("\nExisting opportunities:")
    for i, file in enumerate(files, 1):
        with open(file, encoding="utf-8") as f:
            try:
                data = json.load(f)
                title = f"{data.get('company')} - {data.get('role')}"
            except:
                title = file.name
        print(f"{i}. {title} ({file.name})")
    choice = input("Select a file to update [number]: ").strip()
    if not choice.isdigit() or int(choice) < 1 or int(choice) > len(files):
        print("Invalid choice.")
        return None
    return files[int(choice) - 1]


def create_new_opportunity():
    print("\n--- New Job Opportunity ---")

    company = prompt("Company name")
    role = prompt("Role title")

    metadata = {
        "timestamp": datetime.now().isoformat(),
        "company": company,
        "role": role,
        "recruiter_name": prompt("Recruiter name", optional=True),
        "recruiter_contact": prompt("Recruiter email or phone", optional=True),
        "job_description": prompt("Paste job description text", optional=True),
        "resume_text": prompt("Paste resume used", optional=True),
        "cover_letter_text": prompt("Paste cover letter used", optional=True),
        "notes": prompt("General notes about the opportunity", optional=True),
        "next_steps": prompt("Expected next steps", optional=True),
        "company_link": prompt("Web link to company/job posting", optional=True),
        "source": prompt("Where did this opportunity come from? (e.g., LinkedIn, referral)", optional=True),
        "active": True,
        "interest_level": int(prompt_choice("Interest level (1-5)", ["1", "2", "3", "4", "5"], default_choice_index=2)),
        "interactions": []
    }

    method = prompt_choice("How did the initial contact happen?", [
        "recruiter_email", "recruiter_call", "inbound_application"
    ], default_choice_index=0)

    initial_note = prompt("Notes about this first interaction", optional=True)

    metadata["interactions"].append({
        "date": datetime.now().isoformat(),
        "type": "initial_contact",
        "method": method,
        "notes": initial_note,
    })

    filename = f"{company.lower().replace(' ', '-')}_{role.lower().replace(' ', '-')}_{datetime.now().isoformat(timespec='minutes').replace(':', '-')}.json"
    filepath = DATA_DIR / filename
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"\n Saved new opportunity to: {filepath.resolve()}")


def update_opportunity(filepath):
    with open(filepath, encoding="utf-8") as f:
        data = json.load(f)

    print(f"\n--- Updating: {data.get('company')} - {data.get('role')} ---")

    while True:
        choice = prompt_choice("What would you like to do?", [
            "Add interaction (follow-up, interview, rejection, offer)",
            "Update interest level",
            "Change next steps",
            "Mark as inactive or rejected",
            "Edit recruiter info",
            "View full details",
            "Exit"
        ])

        if choice == "Add interaction (follow-up, interview, rejection, offer)":
            interaction_type = prompt_choice("Interaction type:", [
                "follow_up", "interview_screen", "interview_technical",
                "interview_final", "rejection", "offer", "other"
            ])
            note = prompt("Notes about this interaction", optional=True)
            data.setdefault("interactions", []).append({
                "date": datetime.now().isoformat(),
                "type": interaction_type,
                "notes": note
            })
            print("Interaction added.")

        elif choice == "Update interest level":
            data["interest_level"] = int(prompt_choice("New interest level (1-5)", ["1", "2", "3", "4", "5"], default_choice_index=2))
            print("Interest level updated.")

        elif choice == "Change next steps":
            data["next_steps"] = prompt("Updated next steps")
            print("Next steps updated.")

        elif choice == "Mark as inactive or rejected":
            status = prompt_choice("New status:", ["inactive", "rejected"])
            data["active"] = False
            data["status"] = status
            print(f"Status set to {status}.")

        elif choice == "Edit recruiter info":
            data["recruiter_name"] = prompt("Recruiter name", optional=True)
            data["recruiter_contact"] = prompt("Recruiter email or phone", optional=True)
            print("Recruiter info updated.")

        elif choice == "View full details":
            print(json.dumps(data, indent=2))

        elif choice == "Exit":
            break

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"\nSaved updates to: {filepath.resolve()}")


def main():
    print("\n--- Job Tracker CLI ---")
    mode = prompt_choice("Choose mode:", ["New opportunity", "Update existing"], default_choice_index=0)

    if mode == "New opportunity":
        create_new_opportunity()
    elif mode == "Update existing":
        file_to_edit = select_existing_opportunity()
        if file_to_edit:
            update_opportunity(file_to_edit)


if __name__ == "__main__":
    main()
