from google.oauth2 import service_account
from googleapiclient.discovery import build
from datetime import datetime
import json
import os
import tqdm

SCOPES = ["https://www.googleapis.com/auth/drive.file",
          "https://www.googleapis.com/auth/drive"]


class DriveResource:
    def __init__(self, drive: DriveController, resource_id : str, meta: dict = None):
        self.drive = drive
        self.id = resource_id
        self.path = None
        if meta:
            self.meta = meta
        else:
            self.meta = drive.get_resource_by_id(self.id)
    
    def get_id(self) -> str:
        return self.id
    def get_name(self) -> str:
        return self.meta['name']

    def move(self, new_folder_id):
        self.drive.move_resource(self.meta, new_folder_id)
    def copy(self, new_folder_id):
        raise NotImplementedError


class File(DriveResource):
    def __init__(self, drive, resource_id, meta = None):
        super().__init__(drive, resource_id, meta)
        self.path = None
    def get_path(self):
        return self.path
    def download(self):
        self.path = self.drive.download_file(self.meta)


class Folder(DriveResource):
    mimetype = "application/vnd.google-apps.folder"

    def get_files(self) -> list[File]:
        files = self.drive.get_child_resources(self.id)
        return [File(self.drive, file['id'], file) for file in files if '.folder' not in file['mimeType']]
    
    def get_folders(self) -> list[Folder]:
        folders = self.drive.get_child_resources(self.id)
        return [Folder(self.drive, folder['id'], folder) for folder in folders if '.folder' in folder['mimeType']]
    
    def create_folder(self, name) -> str:
        return self.drive.create_resource(self.id, name, Folder.mimetype)
    
    def download_files(self) -> list[File]:
        files = self.get_files()
        for file in tqdm.tqdm(files):
            file.download()
        return files


class DriveController():
    def __init__(self, service_account_file, cache_dir: str):
        creds = service_account.Credentials.from_service_account_file(
            service_account_file, scopes=SCOPES
        )
        self.service = build("drive", "v3", credentials=creds)
        self.cache_dir = cache_dir
        if not os.path.isdir(cache_dir):
            os.mkdir(cache_dir)
    
    def get_resource_by_id(self, resource_id: str):
        return self.service.files().get(
            fields="id,name,parents,mimeType,createdTime,modifiedTime",
            fileId=resource_id
        ).execute()
    
    def get_child_resources(self, parent_id: str):
        return self.find_resource(f"'{parent_id}' in parents")
    
    def find_resource(self, query: str):
        return self.service.files().list(
            fields="files(id,name,parents,mimeType,createdTime,modifiedTime)",
            q=query
        ).execute()["files"]
    
    def download_file(self, file_meta):
        file_path = f"{self.cache_dir}/{file_meta["id"]}"
        mtime = datetime.fromisoformat(file_meta["modifiedTime"].replace("Z", "+00:00"))

        if os.path.isfile(file_path) and os.path.getmtime(file_path) >= mtime.timestamp():
            return file_path
        with open(file_path, "wb") as file:
            file.write(self.service.files().get_media(fileId=file_meta["id"]).execute())
        return file_path
    
    def create_resource(self, parent_id, resource_name, mimetype) -> str:
        file_metadata = {
            "name": resource_name,
            "mimeType": mimetype,
            "parents": [parent_id]
        }
        file = self.service.files().create(body=file_metadata, fields="id").execute()
        return file.get("id")
    
    def move_resource(self, resource_meta, new_parent_id):
        previous_parents = ",".join(resource_meta["parents"])
        file = (
            self.service.files()
            .update(
                fileId=resource_meta["id"],
                addParents=new_parent_id,
                removeParents=previous_parents,
                fields="id, parents",
            )
            .execute()
        )
        return file.get("parents")
