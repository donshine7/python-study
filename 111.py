import shutil
import os

# Define the source and destination paths
source_base_path = r"C:\Users\donsh\Desktop\OneDrive\Desktop\[영어]\111"
destination_path = r"C:\Users\donsh\AppData\Roaming\Anki2\사용자 1\collection.media"

# Create the destination directory if it doesn't exist
os.makedirs(destination_path, exist_ok=True)

# Loop through the folders from part5 to part24
for i in range(5, 25):  # Range goes up to 25 because it's exclusive
    folder_name = f"Diary of a Wimpy Kid AudioBook 1_part{i}_sentences"
    source_folder_path = os.path.join(source_base_path, folder_name)

    # Check if the source folder exists
    if os.path.exists(source_folder_path):
        print(f"Copying files from: {source_folder_path}")
        # Iterate over all files in the source folder
        for filename in os.listdir(source_folder_path):
            source_file_path = os.path.join(source_folder_path, filename)
            destination_file_path = os.path.join(destination_path, filename)

            # Copy the file
            try:
                shutil.copy2(source_file_path, destination_file_path)
                # print(f"Copied: {filename}") # Uncomment to see each file copied
            except Exception as e:
                print(f"Error copying {filename}: {e}")
    else:
        print(f"Source folder not found: {source_folder_path}")

print("\nFile copy operation complete.")