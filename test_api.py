import google.generativeai as genai
genai.configure(api_key="AIzaSyDsUlgoy6tbxdxcOeGw3OaCWGWoRO2s9Vo")

for m in genai.list_models():
    if "generateContent" in m.supported_generation_methods:
        print(m.name)