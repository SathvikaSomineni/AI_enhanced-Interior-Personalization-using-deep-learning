import sqlite3
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import seaborn as sns
import matplotlib.pyplot as plt

# Load predictions from history.db
conn = sqlite3.connect("history.db")

# Load original predictions
df_history = pd.read_sql_query("SELECT image_path, room_type FROM history", conn)

# Load corrections (if any) – assume corrected ones are the ground truth
df_corrections = pd.read_sql_query("SELECT image_path, corrected_room_type FROM corrections", conn)

conn.close()

# Use corrected room types as ground truth where available
df = df_history.copy()
df['image_name'] = df['image_path'].apply(lambda x: x.split('/')[-1])

# Merge ground truth from corrections
df_corrections['image_name'] = df_corrections['image_path'].apply(lambda x: x.split('/')[-1])
df_merged = pd.merge(df, df_corrections[['image_name', 'corrected_room_type']], on='image_name', how='left')

df_merged['actual'] = df_merged['corrected_room_type'].fillna(df_merged['room_type'])
df_merged['predicted'] = df_merged['room_type']

# Drop any rows with missing values (optional)
df_final = df_merged.dropna(subset=['actual', 'predicted'])

# Metrics
print("\n📊 Classification Report:")
print(classification_report(df_final['actual'], df_final['predicted']))

accuracy = accuracy_score(df_final['actual'], df_final['predicted'])
print(f"\n✅ Accuracy: {accuracy:.2%}")

# Confusion Matrix
labels = sorted(df_final['actual'].unique())
cm = confusion_matrix(df_final['actual'], df_final['predicted'], labels=labels)

# Visualize
plt.figure(figsize=(8, 6))
sns.heatmap(pd.DataFrame(cm, index=labels, columns=labels), annot=True, fmt='d', cmap="Blues")
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.title("Room Type Detection Confusion Matrix")
plt.tight_layout()
plt.show()
