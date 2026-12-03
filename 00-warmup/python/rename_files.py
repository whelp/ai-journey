import os
import sys
def rename_file_suffix(folder_path="test_files", prefix="W1_", suffix="_demo"):
    if os.path.isabs(folder_path):
        if not os.path.exists(folder_path):
            print("文件目录不存在")
            return
    else:
        if not os.path.exists(os.path.join(os.getcwd(), folder_path)):
            print("文件目录不存在")
            return
    
    filenames = os.listdir(folder_path)

    count = 0
    for filename in filenames: 
        if not filename.endswith(".txt") or not os.path.isfile(os.path.join(folder_path, filename)):
            continue
        else:
            name, _ = filename.rsplit(".", 1)
            new_filename = name
            if new_filename.startswith(prefix) and new_filename.endswith(suffix):
                continue
            if not new_filename.startswith(prefix):
                new_filename = f"{prefix}{new_filename}"
            if not new_filename.endswith(suffix):
                new_filename = f"{new_filename}{suffix}"
            new_filename = f"{new_filename}.txt"
            if os.path.exists(os.path.join(folder_path, new_filename)):
                print(f"当前文件{new_filename}已存在")
                continue
            os.rename(os.path.join(folder_path, filename), os.path.join(folder_path, new_filename))
            count = count + 1
    print(f"处理了{count}个文件")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if len(sys.argv) >= 2:
            folder_path = sys.argv[1]
        else:
            folder_path="test_files"
        if len(sys.argv) >= 3:
            prefix = sys.argv[2]
        else:
            prefix="W1_"
        if len(sys.argv) >= 4:
            suffix = sys.argv[3]
        else:
            suffix="_demo"
        rename_file_suffix(folder_path, prefix, suffix)
    else:
        rename_file_suffix()
    
