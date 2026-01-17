import torch
import torch.nn as nn
import torchvision.models as models
import torch.optim as optim
from torchvision import transforms
from torch.utils.data import Dataset, DataLoader
import numpy as np

# ==== Keypoint Detection Model ====

class CourtKeypointModel(nn.Module):
    def __init__(self, num_keypoints=8):
        super().__init__()
        self.backbone = models.resnet18(pretrained=True)
        self.backbone.fc = nn.Linear(self.backbone.fc.in_features, num_keypoints * 2)

    def forward(self, x):
        return self.backbone(x).view(x.size(0), -1, 2)


# ==== Dummy Dataset (Replace with your own) ====

class DummyKeypointDataset(Dataset):
    def __init__(self, num_samples=100, num_keypoints=8):
        self.num_samples = num_samples
        self.num_keypoints = num_keypoints
        self.transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Resize((224, 224))
        ])

    def __len__(self):
        return self.num_samples

    def __getitem__(self, idx):
        image = np.random.randint(0, 255, (3, 224, 224), dtype=np.uint8)
        keypoints = np.random.rand(self.num_keypoints, 2)
        image = torch.tensor(image / 255., dtype=torch.float32)
        keypoints = torch.tensor(keypoints, dtype=torch.float32)
        return image, keypoints


# ==== Training ====

def train():
    num_keypoints = 8
    model = CourtKeypointModel(num_keypoints=num_keypoints)
    model.train()

    dataset = DummyKeypointDataset(num_samples=200, num_keypoints=num_keypoints)
    dataloader = DataLoader(dataset, batch_size=8, shuffle=True)

    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    for epoch in range(5):  # Keep epochs low for testing
        total_loss = 0
        for images, keypoints in dataloader:
            preds = model(images)
            loss = criterion(preds, keypoints)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        print(f"Epoch {epoch+1}: Loss = {total_loss:.4f}")

    # Save model
    torch.save(model.state_dict(), "keypoints_model.pth")
    print("Model saved as keypoints_model.pth")


if __name__ == "__main__":
    train()
