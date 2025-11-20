from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from openai import OpenAI
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
CORS(app)

# Configuration for file uploads
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    # Handle text message
    message = request.form.get('message', '')
    
    # Handle file uploads
    files = request.files.getlist('files')
    file_info = []
    
    for file in files:
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            file_info.append({
                'name': filename,
                'size': os.path.getsize(filepath),
                'path': filepath
            })
    
    if not message and not file_info:
        return jsonify({'error': 'No message or files provided'}), 400
    
    try:
        # Build the prompt including file info if available
        prompt = message
        if file_info:
            prompt += "\n\nAttached files:\n" + "\n".join([f"- {f['name']} ({f['size']} bytes)" for f in file_info])
        
        # Initialize OpenAI client with proper authentication
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key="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",
        )
        
        completion = client.chat.completions.create(
            extra_headers={
                "HTTP-Referer": "http://127.0.0.1:2005",  # Your site URL
                "X-Title": "VibeChat",  # Your app name
            },
            model="google/gemma-3n-e2b-it:free",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        # Check if the response has the expected structure
        if (completion and 
            hasattr(completion, 'choices') and 
            len(completion.choices) > 0 and 
            hasattr(completion.choices[0], 'message') and 
            hasattr(completion.choices[0].message, 'content')):
            
            response = completion.choices[0].message.content
            return jsonify({'response': response})
        else:
            print(f"Unexpected API response structure: {completion}")
            return jsonify({'error': 'Unexpected response format from AI service'}), 500
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({'error': 'Failed to generate response'}), 500

if __name__ == '__main__':
    # Create upload folder if it doesn't exist
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    app.run(debug=True, port=2005)


        
