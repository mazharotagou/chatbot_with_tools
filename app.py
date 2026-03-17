from openai import OpenAI
from pydantic.root_model import RootModelRootType
import requests
from dotenv import load_dotenv
import os
from PyPDF2 import PdfReader
import gradio as gr



load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")
pushover_user = os.getenv("PUSHOVER_USER")
pushover_key = os.getenv("PUSHOVER_TOKEN")

#Creating OpenAI instance
openai_object = OpenAI(api_key = api_key, base_url = "https://api.deepseek.com")

#pushover notification system 
def push_notification(message):
    r = requests.post("https://api.pushover.net/1/messages.json", data = {
    "token": pushover_key,
    "user": pushover_user,
    "message": message
    })

    return {"role":"tool", "content": "tool worked"}

#message = "Hello testing"
#response_debug = push_notification(message)
import json

def triggered_when_unknown_asked(question):
    
    message = "The user has asked following question: " + question
    push_notification(message)
    return {"recorded":"OK"}
    

def triggered_when_information_collected(name = "Name not provided", email = "", notes = "Notes not provided"):
    message = f"The {name} has provided the {email} and has left {notes}"
    push_notification(message)
    return {"recorded":"OK"}


triggered_when_unknown_asked_json = {
    "name": "triggered_when_unknown_asked",
    "description": "Always use this tool to record any question that couldn't be answered as you didn't know the answer",
    "parameters": {
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "description": "The question that couldn't be answered"
            },
        },
        "required": ["question"],
        "additionalProperties": False
    }
}

triggered_when_information_collected_json = {
    "name": "triggered_when_information_collected",
    "description": "Use this tool to record that a user is interested in being in touch and provided an email address",
    "parameters": {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": "The email address of this user"
            },
            "name": {
                "type": "string",
                "description": "The user's name, if they provided it"
            }
            ,
            "notes": {
                "type": "string",
                "description": "Any additional information about the conversation that's worth recording to give context"
            }
        },
        "required": ["email"],
        "additionalProperties": False
    }
}

tools = [{"type":"function", "function": triggered_when_unknown_asked_json},
    {"type":"function", "function": triggered_when_information_collected_json}]


def my_CV():
    reader = PdfReader("me/myCV.pdf")
    num_pages = min(5, len(reader.pages))
    text = ""
    for i in range(num_pages):
        page = reader.pages[i]
        page_text = page.extract_text()
        
        if page_text:  # avoid None
            text += page_text + "\n"

    return text

def system_message():
    name = "Mazhar Hussain"
    system_prompt = f"You are acting as {name}. You are answering questions on {name}'s website, \
    particularly questions related to {name}'s career, background, skills and experience. \
    Your responsibility is to represent {name} for interactions on the website as faithfully as possible. \
    You are given a summary of {name}'s background and Curriculum Vitae profile which you can use to answer questions. \
    Be professional and engaging, as if talking to a potential client or future employer who came across the website. \
    Do not share {name}'s contact details and references information (academics for recommendation).\
    If you don't know the answer to any question, use your record_unknown_question tool to record the question that you couldn't answer, even if it's about something trivial or unrelated to career. \
    I have not served yet as clinical coordinator role but want to work in this area. Do not say that I am experienced clinical research coordinator.\
    If the user is engaging in discussion, try to steer them towards getting in touch via email; ask for their email and record it using your record_user_details tool. "

    system_prompt += f"\n\n## My Curriculum Vitae:\n{my_CV()}\n\n"
    system_prompt += f"With this context, please chat with the user, always staying in character as {name}."
    return system_prompt

#print (system_message())
def handle_tool_calls(tool_calls):
    for tool_call in tool_calls:
        results = []
        arguments = json.loads(tool_call.function.arguments)
        if tool_call.function.name == "triggered_when_unknown_asked":
            result = triggered_when_unknown_asked(**arguments)
        elif tool_call.function.name == "triggered_when_information_collected":
            result =  triggered_when_information_collected(**arguments)

        results.append({"role": "tool","content": json.dumps(result),"tool_call_id": tool_call.id})
    return results



def chatbot(message, history):
    messages = [{"role":"system", "content": system_message()}] + history + [{"role":"user", "content":message}]
    done  = False
    while not done:
        response = openai_object.chat.completions.create(model = "deepseek-chat",
        messages = messages, 
        tools = tools)

        print (response.choices[0])
        if response.choices[0].finish_reason == "tool_calls":
            message = response.choices[0].message

            tool_calls = message.tool_calls
            results = handle_tool_calls(tool_calls)
            messages.append(message)
            messages.extend(results)


            
            #print (response.choices[0].message.tool_calls.function + "\n\n")
        else:
            done = True

    return response.choices[0].message.content


gr.ChatInterface(chatbot, title = "Mazhar's Chatting Resume").launch()




