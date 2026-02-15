import json
import os
from drive import DriveController, Folder, File
from openapi import OpenAPI
import tqdm
import datetime


# ========== CONFIG ==========
INPUT_FOLDER_ID = "1B4OJnRB0D5yxBvBdd12DiVzDOM5jg8FN"
OUTPUT_FOLDER_ID = "1WmGSBunQqvdRgwKoeGQxJ-B3UBlA0XVT"
ROOT_FOLDER_ID = "1nmq8r39FVIRqDZ_3J-TuUD9aMRHThm4y"
SCORE_THRESHOLD=85
# ============================
OPENAI_API_KEY_FILE="creds/openai-api-key.txt"
SERVICE_ACCOUNT_FILE = "creds/photo-curator-486913-e8efc4ed01af.json"


if __name__ == "__main__":
    prompt = open("prompt.txt").read()

    now = datetime.datetime.now()
    cache_dir = ".drive_cache"

    drive_controller = DriveController(SERVICE_ACCOUNT_FILE, cache_dir)
    root_folder = Folder(drive_controller, ROOT_FOLDER_ID)
    input_folder = Folder(drive_controller, INPUT_FOLDER_ID)

    openapi = OpenAPI(OPENAI_API_KEY_FILE, "gpt-4o-mini")

    output_folder = Folder(drive_controller, root_folder.create_folder(f"{now}"))
    approved_folder_id = output_folder.create_folder("approved")
    rejected_folder_id = output_folder.create_folder("rejected")
    output_folder.move(OUTPUT_FOLDER_ID)

    print(f"Downloading folder {INPUT_FOLDER_ID}...")
    file_list = input_folder.download_files()

    print(f"Analyzing Images...")
    results = []
    for file in tqdm.tqdm(file_list):
        result = {
            'id': file.get_id(),
            'name': file.get_name(),
            'result': json.loads(
                openapi.analyse_image(file.get_path(), prompt)
            ),
        }
        results.append(result)

        if result['result']['overall_score'] > SCORE_THRESHOLD:
            file.move(approved_folder_id)
        else:
            file.move(rejected_folder_id)
    
    with open(f"{cache_dir}/result_{now}.json", "w") as file:
        json.dump(results, file, indent=2)
    
    print("Done! Results saved to results.json")
