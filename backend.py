from flask import Flask, request, jsonify
from ultralytics import YOLO
import torch
from torchvision.models.segmentation import deeplabv3_resnet50
from efficientnet_pytorch import EfficientNet
from PIL import Image, ImageDraw, ExifTags
import cv2
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
import os
import sqlite3
from datetime import datetime
import json
import glob

app = Flask(__name__)

# Load models
try:
    yolo_model = YOLO('yolov8n.pt')  # Pre-trained YOLOv8
    deeplab_model = deeplabv3_resnet50(pretrained=True).eval()
    efficientnet_model = EfficientNet.from_pretrained('efficientnet-b0')
    print("All models loaded successfully")
except Exception as e:
    print(f"Warning: Could not load all models: {e}")
    yolo_model = None
    deeplab_model = None
    efficientnet_model = None

# Room type detection keywords
ROOM_KEYWORDS = {
    'bedroom': ['bed', 'mattress', 'pillow', 'wardrobe', 'dresser', 'nightstand'],
    'living_room': ['sofa', 'couch', 'coffee table', 'tv', 'armchair', 'recliner'],
    'dining_room': ['dining table', 'chair', 'dining', 'table', 'seater'],
    'kitchen': ['kitchen', 'stove', 'refrigerator', 'sink', 'cabinet'],
    'office': ['desk', 'computer', 'office chair', 'bookshelf', 'study'],
    'outdoor': ['garden', 'patio', 'balcony', 'outdoor', 'swing', 'garden chair']
}

# Furniture categories and their room compatibility
FURNITURE_COMPATIBILITY = {
    'bedroom': ['Bed', 'Wardrobes', 'Mattress', 'Furnishings', 'Home_Decor'],
    'living_room': ['Sofa', 'Center_Table', 'Chairs', 'Recliner', 'Home_Decor', 'Furnishings'],
    'dining_room': ['Dining', 'Chairs', 'Center_Table', 'Furnishings'],
    'kitchen': ['Home_Decor', 'Furnishings'],
    'office': ['Office', 'Chairs', 'Bookshelves', 'Home_Decor'],
    'outdoor': ['Outdoor', 'Home_Decor']
}

# Initialize dataset
def load_dataset():
    """Load furniture dataset from the dataset directory"""
    furniture_data = []
    
    # Walk through all subdirectories in dataset
    for category in os.listdir('dataset'):
        category_path = os.path.join('dataset', category)
        if os.path.isdir(category_path):
            for subcategory in os.listdir(category_path):
                subcategory_path = os.path.join(category_path, subcategory)
                if os.path.isdir(subcategory_path):
                    # Get all images in this subcategory
                    images = glob.glob(os.path.join(subcategory_path, '*.jpg'))
                    for image_path in images:
                        # Extract information from path
                        filename = os.path.basename(image_path)
                        furniture_data.append({
                            'category': category,
                            'subcategory': subcategory,
                            'image_path': image_path,
                            'filename': filename
                        })
    
    return pd.DataFrame(furniture_data)

# Load dataset
furniture_dataset = load_dataset()
print(f"Loaded {len(furniture_dataset)} furniture items")

# SQLite database for feedback and history
def init_db():
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS history 
                 (user_id TEXT, image_path TEXT, room_type TEXT, suggestions TEXT, timestamp TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS feedback 
                 (user_id TEXT, suggestion_id TEXT, rating INTEGER, comments TEXT, timestamp TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS corrections (user_id TEXT, image_path TEXT, detected_room_type TEXT, corrected_room_type TEXT, timestamp TEXT)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/upload_dataset', methods=['POST'])
def upload_dataset():
    """Endpoint to upload a dataset of images."""
    if 'images' not in request.files:
        return jsonify({'error': 'No images uploaded'}), 400
    uploaded_files = request.files.getlist('images')
    if not uploaded_files or all(file.filename == '' for file in uploaded_files):
        return jsonify({'error': 'No selected image files'}), 400

    dataset_dir = os.path.join('dataset', 'images')
    os.makedirs(dataset_dir, exist_ok=True)
    new_items = []

    for file in uploaded_files:
        if file and file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            image_path = os.path.join(dataset_dir, file.filename)
            file.save(image_path)
            new_items.append(image_path)

    return jsonify({'status': 'Dataset uploaded successfully', 'items': len(new_items)})

@app.route('/upload', methods=['POST'])
def upload_image():
    user_id = request.form.get('user_id', 'default_user')
    budget = float(request.form.get('budget', 1000))
    style_preference = request.form.get('style', 'modern')
    override_room_type = request.form.get('override_room_type', None)

    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400
    image = request.files['image']
    if image.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    image_path = os.path.join('uploads', image.filename)
    os.makedirs(os.path.dirname(image_path) or '.', exist_ok=True)
    image.save(image_path)
    
    was_already_corrected = False
    try:
        # Check for past corrections first
        conn = sqlite3.connect('history.db')
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS corrections (user_id TEXT, image_path TEXT, detected_room_type TEXT, corrected_room_type TEXT, timestamp TEXT)''')
        c.execute("SELECT corrected_room_type FROM corrections WHERE user_id = ? AND image_path = ? ORDER BY timestamp DESC LIMIT 1", (user_id, image_path))
        past_correction = c.fetchone()
        conn.close()

        # Process image
        room_analysis, suggestions, output_path = analyze_room_and_recommend(image_path, budget, style_preference)
        detected_room_type = room_analysis['room_type']
        
        effective_room_type = None
        if override_room_type: # A new correction is being submitted
            effective_room_type = override_room_type
            # Save the new correction
            conn = sqlite3.connect('history.db')
            c = conn.cursor()
            c.execute("INSERT INTO corrections (user_id, image_path, detected_room_type, corrected_room_type, timestamp) VALUES (?, ?, ?, ?, datetime('now'))", (user_id, image_path, detected_room_type, override_room_type))
            conn.commit()
            conn.close()
        elif past_correction: # A past correction exists
            effective_room_type = past_correction[0]
            was_already_corrected = True

        # If room type is overridden (past or present), re-generate suggestions
        if effective_room_type:
            room_analysis['room_type'] = effective_room_type
            suggestions = get_furniture_recommendations(effective_room_type, room_analysis['room_size'], room_analysis['color_scheme'], budget, style_preference, room_analysis['existing_objects'])

    except Exception as e:
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500

    # Store in history
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute("INSERT INTO history (user_id, image_path, room_type, suggestions, timestamp) VALUES (?, ?, ?, ?, datetime('now'))",
              (user_id, image_path, room_analysis['room_type'], json.dumps(suggestions)))
    conn.commit()
    conn.close()

    return jsonify({
        'room_analysis': room_analysis,
        'suggestions': suggestions, 
        'output_image': output_path,
        'was_already_corrected': was_already_corrected
    })

@app.route('/feedback', methods=['POST'])
def submit_feedback():
    user_id = request.form.get('user_id', 'default_user')
    suggestion_id = request.form.get('suggestion_id')
    try:
        rating = int(request.form.get('rating'))
    except ValueError:
        return jsonify({'error': 'Invalid rating'}), 400
    comments = request.form.get('comments', '')

    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute("INSERT INTO feedback (user_id, suggestion_id, rating, comments, timestamp) VALUES (?, ?, ?, ?, datetime('now'))",
              (user_id, suggestion_id, rating, comments))
    conn.commit()
    conn.close()

    return jsonify({'status': 'success'})

@app.route('/history/<user_id>', methods=['GET'])
def get_history(user_id):
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute("SELECT * FROM history WHERE user_id = ?", (user_id,))
    history = c.fetchall()
    conn.close()
    return jsonify(history)

def analyze_room_and_recommend(image_path, budget, style_preference):
    """Analyze room and recommend furniture"""
    
    # 1. Object Detection to identify existing furniture
    existing_objects = []
    if yolo_model:
        try:
            results = yolo_model(image_path)
            existing_objects = [result.names[int(cls)] for result in results for cls in result.boxes.cls] if results else []
        except Exception as e:
            print(f"YOLO detection failed: {e}")
    
    # 2. Room Type Detection
    room_type = detect_room_type(existing_objects)
    
    # 3. Room Size Analysis
    room_size = analyze_room_size(image_path)
    
    # 4. Color Analysis
    color_scheme = analyze_color_scheme(image_path)
    
    # 5. Get Recommendations
    recommendations = get_furniture_recommendations(room_type, room_size, color_scheme, budget, style_preference, existing_objects)
    
    # 6. Generate Output Image
    output_path = generate_output_image(image_path, recommendations)
    
    room_analysis = {
        'room_type': room_type,
        'room_size': room_size,
        'color_scheme': color_scheme,
        'existing_objects': existing_objects
    }
    
    return room_analysis, recommendations, output_path

def detect_room_type(existing_objects):
    """Detect room type based on existing objects"""
    object_text = ' '.join(existing_objects).lower()
    
    # Check for outdoor indicators
    if any(keyword in object_text for keyword in ['garden', 'patio', 'balcony', 'outdoor', 'swing']):
        return 'outdoor'
    
    # Check for specific room types
    for room_type, keywords in ROOM_KEYWORDS.items():
        if room_type != 'outdoor':  # Already checked
            if any(keyword in object_text for keyword in keywords):
                return room_type
    
    # Default based on most common objects
    if 'bed' in object_text or 'mattress' in object_text:
        return 'bedroom'
    elif 'sofa' in object_text or 'couch' in object_text:
        return 'living_room'
    elif 'dining' in object_text or 'table' in object_text:
        return 'dining_room'
    elif 'desk' in object_text or 'computer' in object_text:
        return 'office'
    else:
        return 'living_room'  # Default

def analyze_room_size(image_path):
    """Analyze room size from image"""
    try:
        image = Image.open(image_path)
        width, height = image.size
        
        # Simple size classification based on image dimensions
        if width * height < 500000:  # Small image
            return 'small'
        elif width * height < 1500000:  # Medium image
            return 'medium'
        else:
            return 'large'
    except:
        return 'medium'

def analyze_color_scheme(image_path):
    """Analyze dominant colors in the room"""
    try:
        image = Image.open(image_path).convert('RGB')
        img_array = np.array(image).reshape(-1, 3)
        kmeans = KMeans(n_clusters=5, random_state=42)
        kmeans.fit(img_array)
        dominant_colors = kmeans.cluster_centers_.astype(int)
        
        # Convert to hex colors
        hex_colors = ['#%02x%02x%02x' % tuple(color) for color in dominant_colors]
        return hex_colors
    except:
        return ['#808080']  # Default gray

def get_furniture_recommendations(room_type, room_size, color_scheme, budget, style_preference, existing_objects):
    """Get furniture recommendations based on room analysis"""
    
    recommendations = []
    
    # Get compatible furniture categories
    compatible_categories = FURNITURE_COMPATIBILITY.get(room_type, ['Home_Decor'])
    
    # Filter dataset by compatible categories
    compatible_items = furniture_dataset[furniture_dataset['category'].isin(compatible_categories)]
    
    if len(compatible_items) == 0:
        # Fallback to general decor items
        compatible_items = furniture_dataset[furniture_dataset['category'] == 'Home_Decor']
    
    # Select recommendations based on room size
    num_recommendations = 3 if room_size == 'small' else 5 if room_size == 'medium' else 7
    
    # Get random recommendations
    if len(compatible_items) > 0:
        selected_items = compatible_items.sample(min(num_recommendations, len(compatible_items)))
        
        for _, item in selected_items.iterrows():
            # Generate estimated price based on category and style
            base_price = get_base_price(item['category'], item['subcategory'])
            estimated_price = min(base_price, budget * 0.3)  # Max 30% of budget per item
            
            recommendation = {
                'category': item['category'],
                'subcategory': item['subcategory'],
                'name': f"{item['subcategory'].replace('_', ' ')}",
                'price': estimated_price,
                'image_path': item['image_path'],
                'compatibility_score': calculate_compatibility_score(item, room_type, style_preference)
            }
            recommendations.append(recommendation)
    
    # Sort by compatibility score
    recommendations.sort(key=lambda x: x['compatibility_score'], reverse=True)
    
    return recommendations[:num_recommendations]

def get_base_price(category, subcategory):
    """Get base price for furniture category"""
    price_ranges = {
        'Bed': {'King_With_Storage': 800, 'Queen_With_Storage': 600, 'Single_Bed': 300},
        'Sofa': {'Fabric_Sofa': 500, 'Leather_Sofas': 800, 'Sofa_Sets': 1200},
        'Chairs': {'Computer_Chairs': 200, 'Office_Chairs': 300, 'Visitor_Chairs': 150},
        'Center_Table': {'Wooden_Center_Tables': 250, 'Glass_Center_Tables': 300},
        'Dining': {'Four_Seater': 400, 'Six_Seater': 600, 'Eight_Seater': 800},
        'Wardrobes': {'Two_Door': 400, 'Three_Door': 600, 'Four_Door': 800},
        'Home_Decor': {'Lighting': 100, 'Wall_Decor': 80, 'Table_Decor': 60},
        'Furnishings': {'Curtains': 120, 'Bed_Linen': 80, 'Cushions_Covers': 40}
    }
    
    return price_ranges.get(category, {}).get(subcategory, 200)

def calculate_compatibility_score(item, room_type, style_preference):
    """Calculate compatibility score for furniture item"""
    score = 0.5  # Base score
    
    # Room type compatibility
    if item['category'] in FURNITURE_COMPATIBILITY.get(room_type, []):
        score += 0.3
    
    # Style preference (simplified)
    if style_preference.lower() in item['subcategory'].lower():
        score += 0.2
    
    return score

def generate_output_image(image_path, recommendations):
    """Generate output image with recommendations overlaid"""
    try:
        image = Image.open(image_path).convert('RGB')
        draw = ImageDraw.Draw(image)
        
        # Add recommendations text
        y_offset = 20
        for i, rec in enumerate(recommendations):
            text = f"{i+1}. {rec['name']} - ${rec['price']}"
            draw.text((10, y_offset), text, fill="white", stroke_width=2, stroke_fill="black")
            y_offset += 25
        
        # Save output
        output_filename = f"output_{os.path.basename(image_path).split('.')[0]}{datetime.now().strftime('%Y%m%d%H%M%S')}.jpg"
        output_path = os.path.join('uploads', output_filename)
        image.save(output_path)
        
        return output_path
    except Exception as e:
        print(f"Error generating output image: {e}")
        return image_path

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)