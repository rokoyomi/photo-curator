import json
import os
from drive import Drive
from openapi import OpenAPI
import tqdm
import datetime


# ========== CONFIG ==========
INPUT_FOLDER_ID = "1B4OJnRB0D5yxBvBdd12DiVzDOM5jg8FN"
FOLDER_ID = "1nmq8r39FVIRqDZ_3J-TuUD9aMRHThm4y"
SCORE_THRESHOLD=85
# ============================
OPENAI_API_KEY_FILE="creds/openai-api-key.txt"
SERVICE_ACCOUNT_FILE = "creds/photo-curator-486913-e8efc4ed01af.json"
OUTPUT_FILE = "results.json"


if __name__ == "__main__":
    prompt = open("prompt.txt").read()

    now = datetime.datetime.now()
    workdir = f"temp/{now}"
    os.mkdir(workdir)

    drive_folder = Drive(SERVICE_ACCOUNT_FILE, workdir)
    openapi = OpenAPI(OPENAI_API_KEY_FILE, "gpt-4o-mini")

    output_folder_id = drive_folder.create_subfolder(FOLDER_ID, f"{now}")
    apprv_folder_id = drive_folder.create_subfolder(output_folder_id, "approve")
    rejct_folder_id = drive_folder.create_subfolder(output_folder_id, "rejected")

    print(f"Downloading folder {INPUT_FOLDER_ID}...")
    drive_folder.download_folder(INPUT_FOLDER_ID)

    file_list = drive_folder.get_file_list(INPUT_FOLDER_ID)

    print(f"Analyzing Images...")
    results = []
    for file in tqdm.tqdm(file_list):
        result = {
            'id': file['id'],
            'name': file['name'],
            'result': json.loads(
                openapi.analyse_image(f"{drive_folder.get_folder_path(INPUT_FOLDER_ID)}/{file['name']}", prompt)
            ),
        }
        results.append(result)

        if result['result']['overall_score'] > SCORE_THRESHOLD:
            drive_folder.move_file(file['id'], apprv_folder_id)
        else:
            drive_folder.move_file(file['id'], rejct_folder_id)
    
    with open(f"{workdir}/{OUTPUT_FILE}", "w") as file:
        json.dump(results, file, indent=2)
    
    print("Done! Results saved to results.json")
