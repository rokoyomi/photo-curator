import torch
import open_clip
from PIL import Image
import numpy as np
from sklearn.cluster import AgglomerativeClustering
import numpy as np
from gdrive_api import File

class Classifier:
    def get_embedding(self, image_file):
        raise NotImplementedError


class Clusterer:
    def __init__(self, classifier: Classifier):
        self.classifier = classifier

    def cluster_embeddings(self, image_files: File, threshold) -> list[list[File]]:
        embeddings = []
        for image_file in image_files:
            emb = self.classifier.get_embedding(image_file)
            if emb is not None:
                embeddings.append(emb)

        if len(embeddings) == 0:
            return []

        if len(embeddings) == 1:
            return [image_files]  # single cluster

        labels = self.get_clusters(np.vstack(embeddings), threshold)

        clusters = {}
        for image_file, label in zip(image_files, labels):
            clusters.setdefault(label, []).append(image_file)
        return list(clusters.values())
    
    def get_clusters(self, X, threshold):
        raise NotImplementedError



class ClipClassifier(Classifier):
    def __init__(self, name, pretrained):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            name, pretrained=pretrained
        )
        self.model = self.model.to(self.device)
        self.model.eval()

    def get_embedding(self, image_file):
        image = self.preprocess(Image.open(image_file.get_path()).convert("RGB")).unsqueeze(0).to(self.device)

        with torch.no_grad():
            features = self.model.encode_image(image)

        features /= features.norm(dim=-1, keepdim=True)
        return features.cpu().numpy()[0]


class CosineClusterer(Clusterer):
    def get_clusters(self, X, threshold):
        clustering = AgglomerativeClustering(
            metric="cosine",
            linkage="average",
            distance_threshold=(1-threshold),
            n_clusters=None
        )

        return clustering.fit_predict(X)
