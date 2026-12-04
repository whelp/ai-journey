# gen_files.py
import os
from datetime import datetime 

def gen_files(folder_path: str = "test_files"):
    """
    folder_path: 批量生成文件目录路径
    无返回值
    """
    filenames = ["apple", "banana", "cat", "dog", "elephant", "frog", "grape", "hello", "island", "java", "python"]
    
    if not os.path.exists(folder_path):
        if os.path.isabs(folder_path):
            print("指定文件夹不存在：", folder_path)
            os.makedirs(folder_path)
            print(f"文件夹{folder_path}创建成功")
        else:
            folder_path = os.path.join(os.getcwd(), folder_path)
            os.makedirs(folder_path)
            print(f"文件夹{folder_path}创建成功")
    
    for filename in filenames:
        if filename not in ["java", "python"]:
            new_filename = f"{filename}.txt"
        else:
            new_filename = f"{filename}.md"
        full_path = os.path.join(folder_path, new_filename)
        with open(full_path, 'w', encoding='utf-8') as f:
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _ = f.write(f"{now} {new_filename}")

    print(f"{len(filenames)}个文件创建成功")

if __name__ == "__main__":
    gen_files()
