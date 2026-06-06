import google.generativeai as genai

genai.configure(api_key="AIzaSyChTl-CjpUeaw5KjakfASkeQWBt-_QanFw")

model = genai.GenerativeModel("gemini-3.1-flash-lite")

response = model.generate_content("Hola")
print(response.text)