# gen_files.py
import os
from datetime import datetime 

def gen_files(folder_path=""):
    """根据文件名随机生成文件及其内容"""
    filenames = ["apple", "banana", "cat", "dog", "elephant", "frog", "grape", "hello", "island", "java", "python"]
    
    if not os.path.exists(folder_path):
        print("文件夹没有指定，使用默认临时文件夹/home/zhuyuan/whelp/ai-journey/test_files")
        folder_path = "/home/zhuyuan/whelp/ai-journey/test_files"

    if not os.path.exists(folder_path):
        print("文件夹不存在，创建文件夹")
        os.mkdir(folder_path)
    
    for filename in filenames:
        new_filename = f"{filename}.txt"
        full_path = os.path.join(folder_path, new_filename)
        with open(full_path, 'w', encoding='utf-8') as f:
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"{now} {new_filename}")

    print(f"{len(filenames)}个文件创建成功")

if __name__ == "__main__":
    gen_files()
