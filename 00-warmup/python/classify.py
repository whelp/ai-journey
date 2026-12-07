# classify.py
# pyright: reportUnusedCallResult=false, reportAny=false

import os
import argparse
import ollama

OLLAMA_HOST = os.environ['OLLAMA_HOST']
# 调用大模型进行分类
def classify(model_name:str ="qwen3:8b", question :str = ""):
    client = ollama.Client(host=f"http://{OLLAMA_HOST}") 
    resp = client.generate(
        model= model_name,
        prompt= f"{question}。请对问题分类，不要任何换行和解释，仅返回JSON。",
        format= {
                    "type": "object",
                        "properties": {
                            "category": {
                                "type": "string",
                                "enum": ["故障", "其他"]
                            }
                        },
                        "required": ["category"]
        },
        options= {"temperature": 0, "num_predict": 128},
        stream= False,
        think= False
    )
    if resp.response:
        return resp.response


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ollama问题分类")
    parser.add_argument("-m", "--model-name", type=str, default="qwen3:8b", help="模型名称")
    parser.add_argument("-q", "--question", type=str, required=True, help="用户问题")
    args = parser.parse_args()
    response = classify(args.model_name, args.question)
    print(response)