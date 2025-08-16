# 🏠 Interior Personalization App

An AI-powered interior design recommendation system that intelligently analyzes room images and suggests furniture and decor items that fit perfectly in your space.

## ✨ Features

- **🤖 Intelligent Room Analysis**: Automatically detects room type (bedroom, living room, kitchen, outdoor, etc.)
- **📏 Room Size Detection**: Analyzes room dimensions and recommends appropriate furniture sizes
- **🎨 Color Scheme Analysis**: Extracts dominant colors from your room for coordinated recommendations
- **🔍 Object Detection**: Identifies existing furniture to avoid duplicates and suggest complementary items
- **💰 Budget-Aware**: Provides recommendations within your specified budget
- **🎯 Style Matching**: Suggests furniture that matches your preferred style (modern, traditional, minimalist, luxury)
- **📊 Comprehensive Dataset**: Uses your extensive furniture dataset with 14+ categories
- **📱 Beautiful UI**: Modern Streamlit interface with real-time analysis

## 🏗️ Project Structure

```
projectnew/
├── app.py              # Streamlit frontend application
├── backend.py          # Flask backend with AI models
├── run_app.py          # Easy startup script
├── requirements.txt    # Python dependencies
├── uploads/           # Directory for uploaded images and outputs
├── dataset/           # Comprehensive furniture dataset
│   ├── Bed/          # Beds, mattresses, bedroom sets
│   ├── Sofa/         # Sofas, recliners, seating
│   ├── Chairs/       # Office, dining, visitor chairs
│   ├── Center_Table/ # Coffee tables, side tables
│   ├── Dining/       # Dining tables and sets
│   ├── Wardrobes/    # Storage solutions
│   ├── Office/       # Office furniture
│   ├── Outdoor/      # Garden and patio furniture
│   ├── Home_Decor/   # Lighting, wall decor, accessories
│   ├── Furnishings/  # Curtains, bedding, cushions
│   └── ...           # And more categories
└── README.md         # This file
```

## 🚀 Quick Start

### Option 1: Easy Startup (Recommended)
```bash
python run_app.py
```
Choose option 3 to start both backend and frontend automatically.

### Option 2: Manual Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Start Backend Server**:
   ```bash
   python backend.py
   ```
   Server runs on `http://localhost:5000`

3. **Start Frontend** (in new terminal):
   ```bash
   streamlit run app.py
   ```
   Web interface opens at `http://localhost:8501`

## 🎯 How It Works

### 1. Room Analysis
The AI analyzes your uploaded room image to determine:
- **Room Type**: Bedroom, living room, dining room, kitchen, office, or outdoor
- **Room Size**: Small, medium, or large based on image dimensions
- **Color Scheme**: 5 dominant colors extracted using K-means clustering
- **Existing Objects**: Furniture and items already in the room

### 2. Smart Recommendations
Based on the analysis, the system recommends:
- **Compatible Furniture**: Items that belong in the detected room type
- **Size-Appropriate**: Fewer items for small rooms, more for large rooms
- **Budget-Friendly**: Items within your specified budget
- **Style-Matched**: Furniture matching your preferred style
- **Complementary**: Items that work well with existing furniture

### 3. Room Types & Compatible Furniture

| Room Type | Compatible Furniture Categories |
|-----------|--------------------------------|
| **Bedroom** | Beds, Wardrobes, Mattresses, Furnishings, Home Decor |
| **Living Room** | Sofas, Center Tables, Chairs, Recliners, Home Decor |
| **Dining Room** | Dining Tables, Chairs, Center Tables, Furnishings |
| **Kitchen** | Home Decor, Furnishings, Kitchen Accessories |
| **Office** | Office Furniture, Chairs, Bookshelves, Home Decor |
| **Outdoor** | Outdoor Furniture, Garden Items, Home Decor |

## 📊 Dataset Categories

Your comprehensive dataset includes:

- **🛏️ Bed**: King/Queen/Single beds, bedroom sets, bunk beds
- **🛋️ Sofa**: Fabric, leather, wooden sofas, sofa sets, recliners
- **🪑 Chairs**: Office, dining, computer, gaming, visitor chairs
- **🪑 Dining**: 4/6/8 seater dining tables and sets
- **🗄️ Wardrobes**: 2/3/4/5 door wardrobes
- **🏢 Office**: Boss tables, computer tables, study tables
- **🌳 Outdoor**: Garden chairs, patio sets, swings, balcony furniture
- **💡 Home Decor**: Lighting, wall decor, table decor, kitchen items
- **🪟 Furnishings**: Curtains, bed linen, cushions, table linen
- **🎁 Giftings**: Showpieces, candles, religious idols, artificial flowers

## 🎨 Usage Guide

### Step 1: Upload Room Image
- Upload any room image (empty or furnished)
- The AI will analyze the image automatically

### Step 2: Set Preferences
- **Style**: Choose modern, traditional, minimalist, or luxury
- **Budget**: Set your maximum budget for recommendations
- **User ID**: Optional identifier for tracking history

### Step 3: Get Recommendations
- Click "Get Recommendations" to receive AI-powered suggestions
- View room analysis results (type, size, colors, objects)
- Browse recommended furniture with prices and compatibility scores
- See annotated output image with recommendations overlaid

### Step 4: Upload Custom Dataset (Optional)
- Upload additional furniture images to expand the recommendation database
- Use the dataset upload feature to add custom items

## 🔧 Technical Details

### AI Models Used
- **YOLOv8**: Object detection to identify existing furniture
- **DeepLabv3+**: Room segmentation for spatial analysis
- **EfficientNet**: Style classification and feature extraction
- **K-Means Clustering**: Color scheme analysis

### API Endpoints
- `POST /upload` - Upload room image and get recommendations
- `POST /upload_dataset` - Upload custom furniture dataset
- `POST /feedback` - Submit user feedback
- `GET /history/<user_id>` - Get user history

### Database
- SQLite database for storing user history and feedback
- Automatic database initialization on first run

## 🛠️ Troubleshooting

### Common Issues

1. **Models Not Loading**:
   - The app includes fallback mechanisms if AI models fail to load
   - Check internet connection for model downloads
   - Ensure sufficient RAM (4GB+ recommended)

2. **Connection Errors**:
   - Make sure backend is running on port 5000
   - Check if frontend is running on port 8501
   - Use `python run_app.py` for automatic startup

3. **Memory Issues**:
   - Close other applications to free up RAM
   - The app will work with reduced functionality if models can't load

4. **Port Conflicts**:
   - Change ports in `backend.py` and `app.py` if needed
   - Default: Backend (5000), Frontend (8501)

### Performance Tips
- Use high-quality room images for better analysis
- Ensure good lighting in room photos
- Upload images in JPG or PNG format
- For large datasets, consider using SSD storage

## 📈 Future Enhancements

- **3D Room Visualization**: Virtual room planning
- **Price Comparison**: Integration with furniture retailers
- **Style Transfer**: Visualize furniture in your room
- **AR Integration**: Augmented reality furniture placement
- **User Preferences**: Learning from user feedback
- **Multi-language Support**: International furniture recommendations

## 🤝 Contributing

This project is designed for educational and demonstration purposes. Feel free to:
- Add new furniture categories
- Improve AI model accuracy
- Enhance the user interface
- Add new features and capabilities

## 📄 License

This project is for educational and demonstration purposes. The furniture dataset and AI models are used for research and development.

---

**🎉 Ready to transform your space? Upload a room image and let AI guide your interior design journey!** 