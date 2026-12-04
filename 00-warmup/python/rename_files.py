from typing import ClassVar

from pydantic import Field
import os
import sys
from pydantic_settings import BaseSettings, SettingsConfigDict, CliApp


# 重命名配置参数
class RenameConfig(BaseSettings):
    # 定义参数从哪获取
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_prefix="RENAME_",
        cli_parse_args=True,
        cli_kebab_case=True,
        extra='ignore',        #忽略未定义的字段
        env_file=".env"
    )

    folder_path: str = Field("test_files", description="目标文件夹路径")
    prefix: str = Field("W1_", description="文件重命名前缀")
    suffix: str = Field("_demo", description="文件重命名后缀")

# 重命名文件名
def rename_file(config: RenameConfig) -> None:
    """
    config: 接收环境遍历，命令行参数等配置参数。
    无返回值
    """
    # 读取三个配置参数
    folder_path = config.folder_path
    prefix = config.prefix
    suffix = config.suffix

    # 文件目录不存在
    if not os.path.isabs(folder_path):
        # 如果传参文件目录路径不是绝对路径则根据当前程序执行所在目录拼接相对目录路径
        folder_path = os.path.join(os.getcwd(), folder_path)
    
    try:
        filenames = os.listdir(folder_path)
    except FileNotFoundError:
        print(f"错误：路径 '{folder_path}' 不存在。")
        sys.exit(1)
    except NotADirectoryError:
        print(f"错误：路径 '{folder_path}' 不是一个目录")
        sys.exit(1)
    except PermissionError:
        print(f"错误：路径 '{folder_path}' 没有读取权限")
        sys.exit(1)
    except OSError:
        print(f"错误：访问 '{folder_path}' 路径发生错误")
        sys.exit(1)

    # 遍历文件夹中所有文件
    success_size = 0
    error_size = 0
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
                print(f"警告：当前文件{new_filename}已存在")
                continue
            try:
                os.rename(os.path.join(folder_path, filename), os.path.join(folder_path, new_filename))
            except PermissionError:
                print(f"错误：目录 '{folder_path}' 下重命名文件 '{filename}' 权限不足")
                error_size = error_size + 1
                continue

            success_size = success_size + 1
    print(f"提示：处理了{success_size}个文件")
    if error_size > 0:
        print(f"提示：有{error_size}个文件处理失败")
        sys.exit(1)

# 主函数
if __name__ == "__main__":
     # 自动支持 --help，自动显示 Field 中的 description
    config = CliApp.run(RenameConfig)
    rename_file(config)
    
