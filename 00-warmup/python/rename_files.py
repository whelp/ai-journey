import os

def rename_file_suffix():
    folder_path = "/home/zhuyuan/whelp/ai-journey/test_files"
    if not os.path.exists(folder_path):
        print("文件目录不存在")
        return
    
    filenames = os.listdir(folder_path)

    for filename in filenames: 
        name, suffix = filename.rsplit(".", 1)
        new_prefix = "W1_"
        new_suffix = "txt"
        new_filename = f"{new_prefix}{name}.{new_suffix}"
        os.rename(os.path.join(folder_path, filename), os.path.join(folder_path, new_filename))
    print(f"处理了{len(filenames)}个文件")


if __name__ == "__main__":
    rename_file_suffix()
