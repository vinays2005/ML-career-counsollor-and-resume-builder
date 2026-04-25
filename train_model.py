import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import pickle

# Load dataset
df = pd.read_csv("dataset/CareerMapping.csv")


# print(df.shape)
# print(df.isnull().sum())
# print(df['Role'].value_counts())


# Features and target
X = df.drop("Role", axis=1)
y = df["Role"]

# Train model
model = RandomForestClassifier(random_state=42)
model.fit(X, y)

# Save model
pickle.dump(model, open("model/career_model.pkl", "wb"))

print("Model trained & saved successfully")


