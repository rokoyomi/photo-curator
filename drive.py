from google.oauth2 import service_account
from googleapiclient.discovery import build
import json
import os
import tqdm

SCOPES = ["https://www.googleapis.com/auth/drive.file",
          "https://www.googleapis.com/auth/drive"]


class Drive:
    def __init__(self, service_account_file, workdir):
        self.workdir = workdir
        self.creds = service_account.Credentials.from_service_account_file(
            service_account_file, scopes=SCOPES
        )
        self.service = build("drive", "v3", credentials=self.creds)

    def get_file_list(self, folder_id):
        with open(self.__get_folder_meta_path(folder_id), "r") as file:
            return json.load(file)
    
    def get_folder_path(self, folder_id):
        return f"{self.workdir}/{folder_id}"
    
    def download_folder(self, folder_id):
        folder_path = self.get_folder_path(folder_id)
        os.mkdir(folder_path)

        print(f"Downloading Remote Folder {folder_id} into {folder_path}")

        files = self.__get_folder_meta(folder_id)
        with open(self.__get_folder_meta_path(folder_id), "w") as file:
            json.dump(files, file, indent=2)
        for file in tqdm.tqdm(files):
            self.__download_file(file['id'], f"{folder_path}/{file['name']}")
    
    def create_subfolder(self, folder_id, folder_name):
        file_metadata = {
            "name": folder_name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [folder_id]
        }
        file = self.service.files().create(body=file_metadata, fields="id").execute()
        return file.get("id")

    def move_file(self, file_id, new_folder_id):
        file = self.service.files().get(fileId=file_id, fields="parents").execute()
        previous_parents = ",".join(file.get("parents"))
        file = (
            self.service.files()
            .update(
                fileId=file_id,
                addParents=new_folder_id,
                removeParents=previous_parents,
                fields="id, parents",
            )
            .execute()
        )
        return file.get("parents")

    def __get_folder_meta_path(self, folder_id):
        return f"{self.get_folder_path(folder_id)}/folder_meta.json"
    def __get_folder_meta(self, folder_id):
        query = f"'{folder_id}' in parents and mimeType contains 'image/'"
        return self.service.files().list(q=query, fields="files(id,name)").execute()["files"]
    def __get_file(self, file_id):
        return self.service.files().get_media(fileId=file_id).execute()
    def __download_file(self, file_id, path):
        with open(path, "wb") as file:
            file.write(self.__get_file(file_id))
