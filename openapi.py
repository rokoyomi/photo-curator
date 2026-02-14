from openai import OpenAI
import base64

class OpenAPI:
    def __init__(self, api_key_file, model="gpt-4o-mini"):
        self.client = OpenAI(api_key=self.__get_api_key(api_key_file))
        self.model = model

    def analyse_image(self, image_path, prompt):
        image64 = self.__get_encoded_image(image_path)
        response = self.client.responses.create(
            model=self.model,
            input=self.__get_input(prompt, image64)
        )
        return response.output_text

    def __get_encoded_image(self, image_path):
        with open(image_path, "rb") as image_file:
            data = image_file.read()
        return base64.b64encode(data).decode("utf-8")
    
    def __get_api_key(self, api_key_file):
        with open(api_key_file) as file:
            return file.read().strip()
    
    def __get_input(self, prompt, image64):
        return [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": prompt
                    },
                    {
                        "type": "input_image",
                        "image_url": f"data:image/jpeg;base64,{image64}",
                    }
                ]
            }
        ]
