import streamlit as st
import requests
import os
import json
import datetime

st.set_page_config(page_title="Interior Personalization App", layout="wide")

st.title("🏠 Interior Personalization App")
st.markdown("Upload a room image and get AI-powered furniture recommendations!")

# Sidebar for settings
with st.sidebar:
    st.header("Settings")
    user_id = st.text_input("User ID", "default_user")
    style = st.selectbox("Style Preference", ["modern", "traditional", "minimalist", "luxury"])
    budget = st.number_input("Budget ($)", min_value=100, value=1000, step=100)
    
    st.header("Room Analysis")
    st.info("The AI will automatically detect:")
    st.write("• Room type (bedroom, living room, etc.)")
    st.write("• Room size")
    st.write("• Color scheme")
    st.write("• Existing furniture")

    # --- History Section ---
    st.header("History")
    history = st.session_state.get("history", [])
    if history:
        for item in reversed(history):
            st.write(f"*File:* {item['file_name']}")
            st.write(f"*Style:* {item['style']}")
            st.write(f"*Budget:* ${item['budget']}")
            st.write(f"*Time:* {item['timestamp']}")
            st.markdown("---")
    else:
        st.write("No history yet.")

# Use tabs for main UI and dataset upload
main_tab, dataset_tab = st.tabs(["Room Recommendation", "Dataset Upload"])

with main_tab:
    col1, col2 = st.columns([1, 1])

    with col1:
        st.header("📤 Upload Room Image")
        uploaded_file = st.file_uploader("Choose a room image", type=["jpg", "png", "jpeg"])
        
        # --- Robust State Management ---
        if 'show_recommendations' not in st.session_state:
            st.session_state.show_recommendations = False
        if 'last_uploaded_file_name' not in st.session_state:
            st.session_state.last_uploaded_file_name = None
        if 'override_room_type' not in st.session_state:
            st.session_state.override_room_type = None

        # Reset state completely if a new file is uploaded
        if uploaded_file and uploaded_file.name != st.session_state.last_uploaded_file_name:
            st.session_state.show_recommendations = False
            st.session_state.override_room_type = None
            st.session_state.last_uploaded_file_name = uploaded_file.name
            # Clear any old submission keys from other images
            for key in list(st.session_state.keys()):
                if key.startswith("room_type_submitted_"):
                    del st.session_state[key]

        if uploaded_file:
            st.image(uploaded_file, caption="Uploaded Room Image", use_container_width=True)
            
            if st.button("🎯 Get Recommendations", type="primary"):
                st.session_state.show_recommendations = True
                st.session_state.override_room_type = None  # Reset for a fresh analysis
                st.rerun()

            if st.session_state.show_recommendations:
                override = st.session_state.get('override_room_type')
                
                with st.spinner("Analyzing room and generating recommendations..."):
                    try:
                        uploaded_file.seek(0)
                        files = {"image": uploaded_file}
                        data = {
                            "user_id": user_id, 
                            "style": style, 
                            "budget": budget,
                            "override_room_type": override
                        }
                        response = requests.post("http://localhost:5000/upload", files=files, data=data)
                        
                        if response.status_code == 200:
                            result = response.json()
                            was_already_corrected = result.get('was_already_corrected', False)

                            # Display room analysis
                            st.success("✅ Analysis Complete!")
                            room_analysis = result.get('room_analysis', {})

                            if was_already_corrected:
                                st.info(f"This room was previously corrected to: *{room_analysis.get('room_type', 'Unknown').replace('_', ' ').title()}*")
                            
                            st.subheader("🏠 Room Analysis")
                            
                            col_a, col_b, col_c = st.columns(3)
                            with col_a:
                                detected_room_type = room_analysis.get('room_type', 'Unknown').replace('_', ' ').title()
                                st.metric("Room Type", detected_room_type)
                            with col_b:
                                st.metric("Room Size", room_analysis.get('room_size', 'Unknown').title())
                            objects = room_analysis.get('existing_objects', [])
                            if objects:
                                with col_c:
                                    st.metric("Objects Detected", len(objects))

                            # Correction UI
                            room_type_options = [
                                ("Bedroom", "bedroom"), ("Living Room", "living_room"), ("Dining Room", "dining_room"),
                                ("Kitchen", "kitchen"), ("Office", "office"), ("Outdoor", "outdoor")
                            ]
                            room_type_labels = [label for label, _ in room_type_options]
                            room_type_values = {label: value for label, value in room_type_options}
                            
                            current_room_type_value = room_analysis.get('room_type', 'unknown')
                            current_label = next((label for label, value in room_type_options if value == current_room_type_value), room_type_labels[0])
                            
                            submitted_key = f"room_type_submitted_{uploaded_file.name}"
                            if submitted_key not in st.session_state:
                               st.session_state[submitted_key] = was_already_corrected

                            st.markdown("*Is the detected room type correct?*")
                            corrected_label = st.selectbox(
                                "Select the correct room type:", room_type_labels,
                                index=room_type_labels.index(current_label),
                                key=f"room_type_correction_{uploaded_file.name}",
                                disabled=st.session_state[submitted_key]
                            )
                            st.text_area(
                                "Feedback (optional):", "",
                                key=f"room_type_feedback_{uploaded_file.name}",
                                disabled=st.session_state[submitted_key]
                            )

                            if st.button("Submit Correction/Feedback", key=f"submit_room_type_feedback_{uploaded_file.name}", disabled=st.session_state[submitted_key]):
                                st.session_state.override_room_type = room_type_values[corrected_label]
                                st.rerun()

                            # Color scheme
                            colors = room_analysis.get('color_scheme', [])
                            if colors:
                                st.write("🎨 Dominant Colors:")
                                cols = st.columns(len(colors))
                                for i, color in enumerate(colors):
                                    with cols[i]:
                                        st.color_picker("", color, disabled=True, key=f"color_{i}")
                            # Existing objects
                            objects = room_analysis.get('existing_objects', [])
                            if objects:
                                st.write("🔍 Objects Detected:")
                                st.write(", ".join(objects))
                            # Recommendations
                            suggestions = result.get('suggestions', [])
                            if suggestions:
                                st.subheader("🛋 Recommended Furniture")
                                for i, item in enumerate(suggestions):
                                    with st.expander(f"{i+1}. {item['name']} - ${item['price']}"):
                                        col_img, col_info = st.columns([1, 2])
                                        with col_img:
                                            if os.path.exists(item['image_path']):
                                                st.image(item['image_path'], use_container_width=True)
                                            else:
                                                st.write("Image not available")
                                        with col_info:
                                            st.write(f"*Category:* {item['category']}")
                                            st.write(f"*Subcategory:* {item['subcategory']}")
                                            st.write(f"*Price:* ${item['price']}")
                                            st.write(f"*Compatibility Score:* {item['compatibility_score']:.2f}")
                            # Output image
                            if 'output_image' in result and os.path.exists(result['output_image']):
                                st.subheader("📸 Annotated Room")
                                st.image(result['output_image'], caption="Room with Recommendations", use_container_width=True)

                            # --- Save history after successful recommendation ---
                            history = st.session_state.get("history", [])
                            history.append({
                                "file_name": uploaded_file.name,
                                "style": style,
                                "budget": budget,
                                "timestamp": str(datetime.datetime.now())
                                # Add more fields as needed
                            })
                            st.session_state["history"] = history

                        else:
                            st.error(f"❌ Error: {response.json().get('error', 'Unknown error')}")
                    except requests.exceptions.ConnectionError:
                        st.error("❌ Cannot connect to backend server. Please make sure the backend is running on http://localhost:5000")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")

with dataset_tab:
    st.header("📊 Dataset Upload")
    st.write("Upload custom furniture images to improve recommendations")
    dataset_files = st.file_uploader("Upload furniture images", type=["jpg", "png", "jpeg"], accept_multiple_files=True, key="dataset_upload")
    if dataset_files:
        st.write(f"Selected {len(dataset_files)} files")
        if st.button("📤 Upload Dataset", key="upload_dataset_btn"):
            with st.spinner("Uploading dataset..."):
                try:
                    files = [("images", (file.name, file, "image/jpeg")) for file in dataset_files]
                    response = requests.post("http://localhost:5000/upload_dataset", files=files)
                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"✅ {result.get('status', 'Upload successful')}")
                        st.write(f"Uploaded {result.get('items', 0)} items")
                    else:
                        st.error(f"❌ Error: {response.json().get('error', 'Unknown error')}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to backend server")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

# Footer
st.markdown("---")
st.markdown("*Instructions:*")
st.markdown("1. Upload a room image (empty or furnished)")
st.markdown("2. Set your style preference and budget")
st.markdown("3. Click 'Get Recommendations' to receive AI-powered furniture suggestions")
st.markdown("4. The system will analyze room type, size, and existing furniture")
st.markdown("5. View recommended items with prices and compatibility scores")
st.markdown("6. Optionally, upload custom furniture images to improve recommendations")