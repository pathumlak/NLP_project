from flask import Flask, render_template, request, jsonify
import pandas as pd
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create uploads folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store the uploaded dataframe in memory
uploaded_data = {}

ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            # Read the file based on extension
            if filename.endswith('.csv'):
                df = pd.read_csv(filepath)
            elif filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(filepath)
            
            # Store dataframe
            uploaded_data['df'] = df
            uploaded_data['filename'] = filename
            
            return jsonify({
                'success': True,
                'message': f'File {filename} uploaded successfully!',
                'filename': filename
            })
        except Exception as e:
            return jsonify({'error': f'Error reading file: {str(e)}'}), 400
    
    return jsonify({'error': 'Invalid file type. Please upload CSV or Excel files.'}), 400

@app.route('/view_shape', methods=['GET'])
def view_shape():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    df = uploaded_data['df']
    shape = df.shape
    
    return jsonify({
        'shape': shape,
        'rows': shape[0],
        'columns': shape[1],
        'filename': uploaded_data.get('filename', 'Unknown')
    })

@app.route('/view_columns', methods=['GET'])
def view_columns():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    df = uploaded_data['df']
    columns = df.columns.tolist()
    
    return jsonify({
        'columns': columns,
        'total_columns': len(columns),
        'filename': uploaded_data.get('filename', 'Unknown')
    })

@app.route('/view_head', methods=['GET'])
def view_head():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    df = uploaded_data['df']
    n = request.args.get('n', default=5, type=int)
    
    # Get first n rows
    head_data = df.head(n)
    
    # Convert to dictionary format for JSON
    head_dict = head_data.to_dict('records')
    columns = df.columns.tolist()
    
    return jsonify({
        'columns': columns,
        'data': head_dict,
        'rows_shown': len(head_dict),
        'filename': uploaded_data.get('filename', 'Unknown')
    })

@app.route('/convert_case', methods=['POST'])
def convert_case():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    case_type = data.get('case_type', 'lower')  # 'lower' or 'upper'
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Convert selected columns to specified case
        for col in columns:
            if col in df.columns:
                # Only convert if column is string type
                if df[col].dtype == 'object':
                    if case_type == 'upper':
                        df[col] = df[col].astype(str).str.upper()
                    else:
                        df[col] = df[col].astype(str).str.lower()
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully converted {len(columns)} column(s) to {case_type}case',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'converted_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error converting case: {str(e)}'}), 400

@app.route('/remove_punctuation', methods=['POST'])
def remove_punctuation():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        import string
        
        # Remove punctuation from selected columns
        for col in columns:
            if col in df.columns:
                # Only process if column is string type
                if df[col].dtype == 'object':
                    # Create translation table to remove punctuation
                    translator = str.maketrans('', '', string.punctuation)
                    df[col] = df[col].astype(str).apply(lambda x: x.translate(translator))
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully removed punctuation from {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error removing punctuation: {str(e)}'}), 400

@app.route('/clean_text', methods=['POST'])
def clean_text():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    remove_digits = data.get('remove_digits', False)
    remove_special = data.get('remove_special', False)
    remove_links = data.get('remove_links', False)
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    if not any([remove_digits, remove_special, remove_links]):
        return jsonify({'error': 'Please select at least one cleaning option'}), 400
    
    df = uploaded_data['df']
    
    try:
        import re
        
        for col in columns:
            if col in df.columns:
                # Only process if column is string type
                if df[col].dtype == 'object':
                    df[col] = df[col].astype(str)
                    
                    # Remove URLs/links (http://, https://, www., etc.)
                    if remove_links:
                        df[col] = df[col].apply(lambda x: re.sub(r'http\S+|www\.\S+', '', x))
                    
                    # Remove digits (0-9)
                    if remove_digits:
                        df[col] = df[col].apply(lambda x: re.sub(r'\d+', '', x))
                    
                    # Remove special characters (keep only letters and spaces)
                    if remove_special:
                        df[col] = df[col].apply(lambda x: re.sub(r'[^a-zA-Z\s]', '', x))
                    
                    # Clean up extra whitespace
                    df[col] = df[col].apply(lambda x: ' '.join(x.split()))
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Build message
        removed_items = []
        if remove_digits:
            removed_items.append('digits')
        if remove_special:
            removed_items.append('special characters')
        if remove_links:
            removed_items.append('links')
        
        message = f'Successfully removed {", ".join(removed_items)} from {len(columns)} column(s)'
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': message,
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error cleaning text: {str(e)}'}), 400

@app.route('/tokenize', methods=['POST'])
def tokenize():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Tokenize selected columns (split text into words)
        for col in columns:
            if col in df.columns:
                # Only process if column is string type
                if df[col].dtype == 'object':
                    # Split text into tokens (words) and join with space
                    # Store as list of tokens (converted to string for display)
                    df[col] = df[col].astype(str).apply(lambda x: x.split())
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully tokenized {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error tokenizing: {str(e)}'}), 400

@app.route('/remove_stopwords', methods=['POST'])
def remove_stopwords():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Common English stop words
        stop_words = {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
            'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
            'to', 'was', 'will', 'with', 'the', 'this', 'but', 'they', 'have',
            'had', 'what', 'when', 'where', 'who', 'which', 'why', 'how',
            'all', 'each', 'every', 'both', 'few', 'more', 'most', 'other',
            'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so',
            'than', 'too', 'very', 'can', 'just', 'should', 'now'
        }
        
        for col in columns:
            if col in df.columns:
                def remove_stops(tokens):
                    # If tokens is a list, filter out stop words
                    if isinstance(tokens, list):
                        return [word for word in tokens if word.lower() not in stop_words]
                    # If it's a string, split first, then filter
                    elif isinstance(tokens, str):
                        words = tokens.split()
                        return [word for word in words if word.lower() not in stop_words]
                    else:
                        return tokens
                
                df[col] = df[col].apply(remove_stops)
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully removed stop words from {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error removing stop words: {str(e)}'}), 400

@app.route('/stemming', methods=['POST'])
def stemming():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Simple Porter Stemmer implementation
        def porter_stem(word):
            word = word.lower()
            
            # Step 1a: plurals
            if word.endswith('sses'):
                word = word[:-2]
            elif word.endswith('ies'):
                word = word[:-2]
            elif word.endswith('ss'):
                pass
            elif word.endswith('s'):
                word = word[:-1]
            
            # Step 1b: past tense
            if word.endswith('eed'):
                if len(word) > 4:
                    word = word[:-1]
            elif word.endswith('ed'):
                word = word[:-2]
            elif word.endswith('ing'):
                word = word[:-3]
            
            # Step 2: common suffixes
            suffixes = {
                'ational': 'ate', 'tional': 'tion', 'enci': 'ence',
                'anci': 'ance', 'izer': 'ize', 'abli': 'able',
                'alli': 'al', 'entli': 'ent', 'eli': 'e',
                'ousli': 'ous', 'ization': 'ize', 'ation': 'ate',
                'ator': 'ate', 'alism': 'al', 'iveness': 'ive',
                'fulness': 'ful', 'ousness': 'ous', 'aliti': 'al',
                'iviti': 'ive', 'biliti': 'ble'
            }
            
            for suffix, replacement in suffixes.items():
                if word.endswith(suffix):
                    word = word[:-len(suffix)] + replacement
                    break
            
            # Step 3: more suffixes
            if word.endswith('icate'):
                word = word[:-3]
            elif word.endswith('ative'):
                word = word[:-5]
            elif word.endswith('alize'):
                word = word[:-3]
            elif word.endswith('iciti'):
                word = word[:-3]
            elif word.endswith('ical'):
                word = word[:-2]
            elif word.endswith('ful'):
                word = word[:-3]
            elif word.endswith('ness'):
                word = word[:-4]
            
            # Step 4: remove common endings
            endings = ['al', 'ance', 'ence', 'er', 'ic', 'able', 'ible', 'ant',
                      'ement', 'ment', 'ent', 'ion', 'ou', 'ism', 'ate',
                      'iti', 'ous', 'ive', 'ize']
            
            for ending in endings:
                if word.endswith(ending) and len(word) > len(ending) + 2:
                    word = word[:-len(ending)]
                    break
            
            return word
        
        for col in columns:
            if col in df.columns:
                def stem_tokens(tokens):
                    # If tokens is a list, stem each word
                    if isinstance(tokens, list):
                        return [porter_stem(word) for word in tokens]
                    # If it's a string, split first, then stem
                    elif isinstance(tokens, str):
                        words = tokens.split()
                        return [porter_stem(word) for word in words]
                    else:
                        return tokens
                
                df[col] = df[col].apply(stem_tokens)
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully applied stemming to {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error applying stemming: {str(e)}'}), 400

@app.route('/lemmatization', methods=['POST'])
def lemmatization():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Lemmatization dictionary - maps words to their base forms
        lemma_dict = {
            # Irregular verbs
            'am': 'be', 'is': 'be', 'are': 'be', 'was': 'be', 'were': 'be', 'been': 'be', 'being': 'be',
            'have': 'have', 'has': 'have', 'had': 'have', 'having': 'have',
            'do': 'do', 'does': 'do', 'did': 'do', 'doing': 'do', 'done': 'do',
            'go': 'go', 'goes': 'go', 'went': 'go', 'going': 'go', 'gone': 'go',
            'get': 'get', 'gets': 'get', 'got': 'get', 'getting': 'get', 'gotten': 'get',
            'make': 'make', 'makes': 'make', 'made': 'make', 'making': 'make',
            'take': 'take', 'takes': 'take', 'took': 'take', 'taking': 'take', 'taken': 'take',
            'see': 'see', 'sees': 'see', 'saw': 'see', 'seeing': 'see', 'seen': 'see',
            'come': 'come', 'comes': 'come', 'came': 'come', 'coming': 'come',
            'think': 'think', 'thinks': 'think', 'thought': 'think', 'thinking': 'think',
            'know': 'know', 'knows': 'know', 'knew': 'know', 'knowing': 'know', 'known': 'know',
            'give': 'give', 'gives': 'give', 'gave': 'give', 'giving': 'give', 'given': 'give',
            'find': 'find', 'finds': 'find', 'found': 'find', 'finding': 'find',
            'tell': 'tell', 'tells': 'tell', 'told': 'tell', 'telling': 'tell',
            'become': 'become', 'becomes': 'become', 'became': 'become', 'becoming': 'become',
            'leave': 'leave', 'leaves': 'leave', 'left': 'leave', 'leaving': 'leave',
            'feel': 'feel', 'feels': 'feel', 'felt': 'feel', 'feeling': 'feel',
            'bring': 'bring', 'brings': 'bring', 'brought': 'bring', 'bringing': 'bring',
            'begin': 'begin', 'begins': 'begin', 'began': 'begin', 'beginning': 'begin', 'begun': 'begin',
            'keep': 'keep', 'keeps': 'keep', 'kept': 'keep', 'keeping': 'keep',
            'hold': 'hold', 'holds': 'hold', 'held': 'hold', 'holding': 'hold',
            'write': 'write', 'writes': 'write', 'wrote': 'write', 'writing': 'write', 'written': 'write',
            'stand': 'stand', 'stands': 'stand', 'stood': 'stand', 'standing': 'stand',
            'hear': 'hear', 'hears': 'hear', 'heard': 'hear', 'hearing': 'hear',
            'let': 'let', 'lets': 'let', 'letting': 'let',
            'mean': 'mean', 'means': 'mean', 'meant': 'mean', 'meaning': 'mean',
            'set': 'set', 'sets': 'set', 'setting': 'set',
            'meet': 'meet', 'meets': 'meet', 'met': 'meet', 'meeting': 'meet',
            'run': 'run', 'runs': 'run', 'ran': 'run', 'running': 'run',
            'pay': 'pay', 'pays': 'pay', 'paid': 'pay', 'paying': 'pay',
            'sit': 'sit', 'sits': 'sit', 'sat': 'sit', 'sitting': 'sit',
            'speak': 'speak', 'speaks': 'speak', 'spoke': 'speak', 'speaking': 'speak', 'spoken': 'speak',
            'lie': 'lie', 'lies': 'lie', 'lay': 'lie', 'lying': 'lie', 'lain': 'lie',
            'lead': 'lead', 'leads': 'lead', 'led': 'lead', 'leading': 'lead',
            'read': 'read', 'reads': 'read', 'reading': 'read',
            'grow': 'grow', 'grows': 'grow', 'grew': 'grow', 'growing': 'grow', 'grown': 'grow',
            'lose': 'lose', 'loses': 'lose', 'lost': 'lose', 'losing': 'lose',
            'fall': 'fall', 'falls': 'fall', 'fell': 'fall', 'falling': 'fall', 'fallen': 'fall',
            'send': 'send', 'sends': 'send', 'sent': 'send', 'sending': 'send',
            'build': 'build', 'builds': 'build', 'built': 'build', 'building': 'build',
            'understand': 'understand', 'understands': 'understand', 'understood': 'understand', 'understanding': 'understand',
            'draw': 'draw', 'draws': 'draw', 'drew': 'draw', 'drawing': 'draw', 'drawn': 'draw',
            'break': 'break', 'breaks': 'break', 'broke': 'break', 'breaking': 'break', 'broken': 'break',
            'spend': 'spend', 'spends': 'spend', 'spent': 'spend', 'spending': 'spend',
            'cut': 'cut', 'cuts': 'cut', 'cutting': 'cut',
            'rise': 'rise', 'rises': 'rise', 'rose': 'rise', 'rising': 'rise', 'risen': 'rise',
            'drive': 'drive', 'drives': 'drive', 'drove': 'drive', 'driving': 'drive', 'driven': 'drive',
            'buy': 'buy', 'buys': 'buy', 'bought': 'buy', 'buying': 'buy',
            'wear': 'wear', 'wears': 'wear', 'wore': 'wear', 'wearing': 'wear', 'worn': 'wear',
            'choose': 'choose', 'chooses': 'choose', 'chose': 'choose', 'choosing': 'choose', 'chosen': 'choose',
            'seek': 'seek', 'seeks': 'seek', 'sought': 'seek', 'seeking': 'seek',
            'throw': 'throw', 'throws': 'throw', 'threw': 'throw', 'throwing': 'throw', 'thrown': 'throw',
            'catch': 'catch', 'catches': 'catch', 'caught': 'catch', 'catching': 'catch',
            'deal': 'deal', 'deals': 'deal', 'dealt': 'deal', 'dealing': 'deal',
            'win': 'win', 'wins': 'win', 'won': 'win', 'winning': 'win',
            'forget': 'forget', 'forgets': 'forget', 'forgot': 'forget', 'forgetting': 'forget', 'forgotten': 'forget',
            'hang': 'hang', 'hangs': 'hang', 'hung': 'hang', 'hanging': 'hang',
            'strike': 'strike', 'strikes': 'strike', 'struck': 'strike', 'striking': 'strike',
            'shoot': 'shoot', 'shoots': 'shoot', 'shot': 'shoot', 'shooting': 'shoot',
            'ride': 'ride', 'rides': 'ride', 'rode': 'ride', 'riding': 'ride', 'ridden': 'ride',
            'sell': 'sell', 'sells': 'sell', 'sold': 'sell', 'selling': 'sell',
            'shake': 'shake', 'shakes': 'shake', 'shook': 'shake', 'shaking': 'shake', 'shaken': 'shake',
            'sing': 'sing', 'sings': 'sing', 'sang': 'sing', 'singing': 'sing', 'sung': 'sing',
            'fly': 'fly', 'flies': 'fly', 'flew': 'fly', 'flying': 'fly', 'flown': 'fly',
            'hide': 'hide', 'hides': 'hide', 'hid': 'hide', 'hiding': 'hide', 'hidden': 'hide',
            
            # Irregular nouns
            'mice': 'mouse', 'children': 'child', 'teeth': 'tooth', 'feet': 'foot', 'geese': 'goose',
            'men': 'man', 'women': 'woman', 'people': 'person', 'oxen': 'ox', 'sheep': 'sheep',
            'deer': 'deer', 'fish': 'fish', 'series': 'series', 'species': 'species',
            
            # Comparatives/Superlatives
            'better': 'good', 'best': 'good', 'worse': 'bad', 'worst': 'bad',
            'more': 'much', 'most': 'much', 'less': 'little', 'least': 'little',
            'further': 'far', 'furthest': 'far', 'farther': 'far', 'farthest': 'far',
            'older': 'old', 'oldest': 'old', 'younger': 'young', 'youngest': 'young',
            'bigger': 'big', 'biggest': 'big', 'smaller': 'small', 'smallest': 'small',
            'longer': 'long', 'longest': 'long', 'shorter': 'short', 'shortest': 'short',
            'higher': 'high', 'highest': 'high', 'lower': 'low', 'lowest': 'low',
            'faster': 'fast', 'fastest': 'fast', 'slower': 'slow', 'slowest': 'slow',
            'stronger': 'strong', 'strongest': 'strong', 'weaker': 'weak', 'weakest': 'weak',
            'happier': 'happy', 'happiest': 'happy', 'easier': 'easy', 'easiest': 'easy',
            'nicer': 'nice', 'nicest': 'nice', 'finer': 'fine', 'finest': 'fine',
            
            # Common -ing, -ed forms
            'running': 'run', 'swimming': 'swim', 'winning': 'win', 'beginning': 'begin',
            'stopping': 'stop', 'planning': 'plan', 'shopping': 'shop', 'sitting': 'sit',
            'getting': 'get', 'putting': 'put', 'cutting': 'cut', 'letting': 'let',
            'hitting': 'hit', 'setting': 'set', 'forgetting': 'forget', 'regretting': 'regret',
            
            # Common regular patterns
            'plays': 'play', 'played': 'play', 'playing': 'play',
            'works': 'work', 'worked': 'work', 'working': 'work',
            'looks': 'look', 'looked': 'look', 'looking': 'look',
            'wants': 'want', 'wanted': 'want', 'wanting': 'want',
            'uses': 'use', 'used': 'use', 'using': 'use',
            'finds': 'find', 'finding': 'find',
            'tries': 'try', 'tried': 'try', 'trying': 'try',
            'calls': 'call', 'called': 'call', 'calling': 'call',
            'asks': 'ask', 'asked': 'ask', 'asking': 'ask',
            'shows': 'show', 'showed': 'show', 'showing': 'show', 'shown': 'show',
            'moves': 'move', 'moved': 'move', 'moving': 'move',
            'lives': 'live', 'lived': 'live', 'living': 'live',
            'believes': 'believe', 'believed': 'believe', 'believing': 'believe',
            'loves': 'love', 'loved': 'love', 'loving': 'love',
            'considers': 'consider', 'considered': 'consider', 'considering': 'consider',
            'appears': 'appear', 'appeared': 'appear', 'appearing': 'appear',
            'produces': 'produce', 'produced': 'produce', 'producing': 'produce',
            'suggests': 'suggest', 'suggested': 'suggest', 'suggesting': 'suggest',
            'requires': 'require', 'required': 'require', 'requiring': 'require',
            'allows': 'allow', 'allowed': 'allow', 'allowing': 'allow',
            'adds': 'add', 'added': 'add', 'adding': 'add',
            'expects': 'expect', 'expected': 'expect', 'expecting': 'expect',
            'decides': 'decide', 'decided': 'decide', 'deciding': 'decide',
            'develops': 'develop', 'developed': 'develop', 'developing': 'develop',
            'continues': 'continue', 'continued': 'continue', 'continuing': 'continue',
            'follows': 'follow', 'followed': 'follow', 'following': 'follow',
            'learns': 'learn', 'learned': 'learn', 'learning': 'learn',
            'changes': 'change', 'changed': 'change', 'changing': 'change',
            'leads': 'lead', 'leading': 'lead',
            'understands': 'understand', 'understanding': 'understand',
            'watches': 'watch', 'watched': 'watch', 'watching': 'watch',
            'creates': 'create', 'created': 'create', 'creating': 'create',
            'carries': 'carry', 'carried': 'carry', 'carrying': 'carry',
            'studies': 'study', 'studied': 'study', 'studying': 'study',
            'provides': 'provide', 'provided': 'provide', 'providing': 'provide',
            'helps': 'help', 'helped': 'help', 'helping': 'help',
            'needs': 'need', 'needed': 'need', 'needing': 'need',
            'feels': 'feel', 'feeling': 'feel',
            'becomes': 'become', 'becoming': 'become',
            'leaves': 'leave', 'leaving': 'leave',
            'brings': 'bring', 'bringing': 'bring',
            'begins': 'begin',
            'keeps': 'keep', 'keeping': 'keep',
            'holds': 'hold', 'holding': 'hold',
            'writes': 'write', 'writing': 'write',
            'stands': 'stand', 'standing': 'stand',
            'hears': 'hear', 'hearing': 'hear',
            'lets': 'let',
            'means': 'mean', 'meaning': 'mean',
            'sets': 'set',
            'meets': 'meet', 'meeting': 'meet',
            'runs': 'run',
            'pays': 'pay', 'paying': 'pay',
            'sits': 'sit',
            'speaks': 'speak', 'speaking': 'speak',
            'lies': 'lie', 'lying': 'lie',
            'reads': 'read', 'reading': 'read',
            'grows': 'grow', 'growing': 'grow',
            'loses': 'lose', 'losing': 'lose',
            'falls': 'fall', 'falling': 'fall',
            'sends': 'send', 'sending': 'send',
            'builds': 'build', 'building': 'build',
            'draws': 'draw', 'drawing': 'draw',
            'breaks': 'break', 'breaking': 'break',
            'spends': 'spend', 'spending': 'spend',
            'cuts': 'cut',
            'rises': 'rise', 'rising': 'rise',
            'drives': 'drive', 'driving': 'drive',
            'buys': 'buy', 'buying': 'buy',
            'wears': 'wear', 'wearing': 'wear',
            'chooses': 'choose', 'choosing': 'choose',
            'seeks': 'seek', 'seeking': 'seek',
            'throws': 'throw', 'throwing': 'throw',
            'catches': 'catch', 'catching': 'catch',
            'deals': 'deal', 'dealing': 'deal',
            'wins': 'win',
            'forgets': 'forget', 'forgetting': 'forget',
            'hangs': 'hang', 'hanging': 'hang',
            'strikes': 'strike', 'striking': 'strike',
            'shoots': 'shoot', 'shooting': 'shoot',
            'rides': 'ride', 'riding': 'ride',
            'sells': 'sell', 'selling': 'sell',
            'shakes': 'shake', 'shaking': 'shake',
            'sings': 'sing', 'singing': 'sing',
            'flies': 'fly',
            'hides': 'hide', 'hiding': 'hide',
        }
        
        def lemmatize_word(word):
            word_lower = word.lower()
            # Check if word is in dictionary
            if word_lower in lemma_dict:
                return lemma_dict[word_lower]
            
            # Handle regular plurals
            if word_lower.endswith('ies') and len(word_lower) > 4:
                return word_lower[:-3] + 'y'
            elif word_lower.endswith('es') and len(word_lower) > 3:
                return word_lower[:-2]
            elif word_lower.endswith('s') and len(word_lower) > 2 and not word_lower.endswith('ss'):
                return word_lower[:-1]
            
            return word_lower
        
        for col in columns:
            if col in df.columns:
                def lemmatize_tokens(tokens):
                    # If tokens is a list, lemmatize each word
                    if isinstance(tokens, list):
                        return [lemmatize_word(word) for word in tokens]
                    # If it's a string, split first, then lemmatize
                    elif isinstance(tokens, str):
                        words = tokens.split()
                        return [lemmatize_word(word) for word in words]
                    else:
                        return tokens
                
                df[col] = df[col].apply(lemmatize_tokens)
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully applied lemmatization to {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error applying lemmatization: {str(e)}'}), 400

@app.route('/lemmatization_old', methods=['POST'])
def lemmatization_old():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Lemmatization dictionary - maps words to their base forms
        lemma_dict = {
            # Irregular verbs
            'am': 'be', 'is': 'be', 'are': 'be', 'was': 'be', 'were': 'be', 'been': 'be', 'being': 'be',
            'have': 'have', 'has': 'have', 'had': 'have', 'having': 'have',
            'do': 'do', 'does': 'do', 'did': 'do', 'doing': 'do', 'done': 'do',
            'go': 'go', 'goes': 'go', 'went': 'go', 'going': 'go', 'gone': 'go',
            'get': 'get', 'gets': 'get', 'got': 'get', 'getting': 'get', 'gotten': 'get',
            'make': 'make', 'makes': 'make', 'made': 'make', 'making': 'make',
            'take': 'take', 'takes': 'take', 'took': 'take', 'taking': 'take', 'taken': 'take',
            'see': 'see', 'sees': 'see', 'saw': 'see', 'seeing': 'see', 'seen': 'see',
            'come': 'come', 'comes': 'come', 'came': 'come', 'coming': 'come',
            'think': 'think', 'thinks': 'think', 'thought': 'think', 'thinking': 'think',
            'know': 'know', 'knows': 'know', 'knew': 'know', 'knowing': 'know', 'known': 'know',
            'give': 'give', 'gives': 'give', 'gave': 'give', 'giving': 'give', 'given': 'give',
            'find': 'find', 'finds': 'find', 'found': 'find', 'finding': 'find',
            'tell': 'tell', 'tells': 'tell', 'told': 'tell', 'telling': 'tell',
            'become': 'become', 'becomes': 'become', 'became': 'become', 'becoming': 'become',
            'leave': 'leave', 'leaves': 'leave', 'left': 'leave', 'leaving': 'leave',
            'feel': 'feel', 'feels': 'feel', 'felt': 'feel', 'feeling': 'feel',
            'bring': 'bring', 'brings': 'bring', 'brought': 'bring', 'bringing': 'bring',
            'begin': 'begin', 'begins': 'begin', 'began': 'begin', 'beginning': 'begin', 'begun': 'begin',
            'keep': 'keep', 'keeps': 'keep', 'kept': 'keep', 'keeping': 'keep',
            'hold': 'hold', 'holds': 'hold', 'held': 'hold', 'holding': 'hold',
            'write': 'write', 'writes': 'write', 'wrote': 'write', 'writing': 'write', 'written': 'write',
            'stand': 'stand', 'stands': 'stand', 'stood': 'stand', 'standing': 'stand',
            'hear': 'hear', 'hears': 'hear', 'heard': 'hear', 'hearing': 'hear',
            'let': 'let', 'lets': 'let', 'letting': 'let',
            'mean': 'mean', 'means': 'mean', 'meant': 'mean', 'meaning': 'mean',
            'set': 'set', 'sets': 'set', 'setting': 'set',
            'meet': 'meet', 'meets': 'meet', 'met': 'meet', 'meeting': 'meet',
            'run': 'run', 'runs': 'run', 'ran': 'run', 'running': 'run',
            'pay': 'pay', 'pays': 'pay', 'paid': 'pay', 'paying': 'pay',
            'sit': 'sit', 'sits': 'sit', 'sat': 'sit', 'sitting': 'sit',
            'speak': 'speak', 'speaks': 'speak', 'spoke': 'speak', 'speaking': 'speak', 'spoken': 'speak',
            'lie': 'lie', 'lies': 'lie', 'lay': 'lie', 'lying': 'lie', 'lain': 'lie',
            'lead': 'lead', 'leads': 'lead', 'led': 'lead', 'leading': 'lead',
            'read': 'read', 'reads': 'read', 'reading': 'read',
            'grow': 'grow', 'grows': 'grow', 'grew': 'grow', 'growing': 'grow', 'grown': 'grow',
            'lose': 'lose', 'loses': 'lose', 'lost': 'lose', 'losing': 'lose',
            'fall': 'fall', 'falls': 'fall', 'fell': 'fall', 'falling': 'fall', 'fallen': 'fall',
            'send': 'send', 'sends': 'send', 'sent': 'send', 'sending': 'send',
            'build': 'build', 'builds': 'build', 'built': 'build', 'building': 'build',
            'understand': 'understand', 'understands': 'understand', 'understood': 'understand', 'understanding': 'understand',
            'draw': 'draw', 'draws': 'draw', 'drew': 'draw', 'drawing': 'draw', 'drawn': 'draw',
            'break': 'break', 'breaks': 'break', 'broke': 'break', 'breaking': 'break', 'broken': 'break',
            'spend': 'spend', 'spends': 'spend', 'spent': 'spend', 'spending': 'spend',
            'cut': 'cut', 'cuts': 'cut', 'cutting': 'cut',
            'rise': 'rise', 'rises': 'rise', 'rose': 'rise', 'rising': 'rise', 'risen': 'rise',
            'drive': 'drive', 'drives': 'drive', 'drove': 'drive', 'driving': 'drive', 'driven': 'drive',
            'buy': 'buy', 'buys': 'buy', 'bought': 'buy', 'buying': 'buy',
            'wear': 'wear', 'wears': 'wear', 'wore': 'wear', 'wearing': 'wear', 'worn': 'wear',
            'choose': 'choose', 'chooses': 'choose', 'chose': 'choose', 'choosing': 'choose', 'chosen': 'choose',
            'seek': 'seek', 'seeks': 'seek', 'sought': 'seek', 'seeking': 'seek',
            'throw': 'throw', 'throws': 'throw', 'threw': 'throw', 'throwing': 'throw', 'thrown': 'throw',
            'catch': 'catch', 'catches': 'catch', 'caught': 'catch', 'catching': 'catch',
            'deal': 'deal', 'deals': 'deal', 'dealt': 'deal', 'dealing': 'deal',
            'win': 'win', 'wins': 'win', 'won': 'win', 'winning': 'win',
            'forget': 'forget', 'forgets': 'forget', 'forgot': 'forget', 'forgetting': 'forget', 'forgotten': 'forget',
            'hang': 'hang', 'hangs': 'hang', 'hung': 'hang', 'hanging': 'hang',
            'strike': 'strike', 'strikes': 'strike', 'struck': 'strike', 'striking': 'strike',
            'shoot': 'shoot', 'shoots': 'shoot', 'shot': 'shoot', 'shooting': 'shoot',
            'ride': 'ride', 'rides': 'ride', 'rode': 'ride', 'riding': 'ride', 'ridden': 'ride',
            'sell': 'sell', 'sells': 'sell', 'sold': 'sell', 'selling': 'sell',
            'shake': 'shake', 'shakes': 'shake', 'shook': 'shake', 'shaking': 'shake', 'shaken': 'shake',
            'sing': 'sing', 'sings': 'sing', 'sang': 'sing', 'singing': 'sing', 'sung': 'sing',
            'fly': 'fly', 'flies': 'fly', 'flew': 'fly', 'flying': 'fly', 'flown': 'fly',
            'hide': 'hide', 'hides': 'hide', 'hid': 'hide', 'hiding': 'hide', 'hidden': 'hide',
            
            # Irregular nouns
            'mice': 'mouse', 'children': 'child', 'teeth': 'tooth', 'feet': 'foot', 'geese': 'goose',
            'men': 'man', 'women': 'woman', 'people': 'person', 'oxen': 'ox', 'sheep': 'sheep',
            'deer': 'deer', 'fish': 'fish', 'series': 'series', 'species': 'species',
            
            # Comparatives/Superlatives
            'better': 'good', 'best': 'good', 'worse': 'bad', 'worst': 'bad',
            'more': 'much', 'most': 'much', 'less': 'little', 'least': 'little',
            'further': 'far', 'furthest': 'far', 'farther': 'far', 'farthest': 'far',
            'older': 'old', 'oldest': 'old', 'younger': 'young', 'youngest': 'young',
            'bigger': 'big', 'biggest': 'big', 'smaller': 'small', 'smallest': 'small',
            'longer': 'long', 'longest': 'long', 'shorter': 'short', 'shortest': 'short',
            'higher': 'high', 'highest': 'high', 'lower': 'low', 'lowest': 'low',
            'faster': 'fast', 'fastest': 'fast', 'slower': 'slow', 'slowest': 'slow',
            'stronger': 'strong', 'strongest': 'strong', 'weaker': 'weak', 'weakest': 'weak',
            'happier': 'happy', 'happiest': 'happy', 'easier': 'easy', 'easiest': 'easy',
            'nicer': 'nice', 'nicest': 'nice', 'finer': 'fine', 'finest': 'fine',
            
            # Common -ing, -ed forms
            'running': 'run', 'swimming': 'swim', 'winning': 'win', 'beginning': 'begin',
            'stopping': 'stop', 'planning': 'plan', 'shopping': 'shop', 'sitting': 'sit',
            'getting': 'get', 'putting': 'put', 'cutting': 'cut', 'letting': 'let',
            'hitting': 'hit', 'setting': 'set', 'forgetting': 'forget', 'regretting': 'regret',
            
            # Common regular patterns
            'plays': 'play', 'played': 'play', 'playing': 'play',
            'works': 'work', 'worked': 'work', 'working': 'work',
            'looks': 'look', 'looked': 'look', 'looking': 'look',
            'wants': 'want', 'wanted': 'want', 'wanting': 'want',
            'uses': 'use', 'used': 'use', 'using': 'use',
            'finds': 'find', 'finding': 'find',
            'tries': 'try', 'tried': 'try', 'trying': 'try',
            'calls': 'call', 'called': 'call', 'calling': 'call',
            'asks': 'ask', 'asked': 'ask', 'asking': 'ask',
            'shows': 'show', 'showed': 'show', 'showing': 'show', 'shown': 'show',
            'moves': 'move', 'moved': 'move', 'moving': 'move',
            'lives': 'live', 'lived': 'live', 'living': 'live',
            'believes': 'believe', 'believed': 'believe', 'believing': 'believe',
            'loves': 'love', 'loved': 'love', 'loving': 'love',
            'considers': 'consider', 'considered': 'consider', 'considering': 'consider',
            'appears': 'appear', 'appeared': 'appear', 'appearing': 'appear',
            'produces': 'produce', 'produced': 'produce', 'producing': 'produce',
            'suggests': 'suggest', 'suggested': 'suggest', 'suggesting': 'suggest',
            'requires': 'require', 'required': 'require', 'requiring': 'require',
            'allows': 'allow', 'allowed': 'allow', 'allowing': 'allow',
            'adds': 'add', 'added': 'add', 'adding': 'add',
            'expects': 'expect', 'expected': 'expect', 'expecting': 'expect',
            'decides': 'decide', 'decided': 'decide', 'deciding': 'decide',
            'develops': 'develop', 'developed': 'develop', 'developing': 'develop',
            'continues': 'continue', 'continued': 'continue', 'continuing': 'continue',
            'follows': 'follow', 'followed': 'follow', 'following': 'follow',
            'learns': 'learn', 'learned': 'learn', 'learning': 'learn',
            'changes': 'change', 'changed': 'change', 'changing': 'change',
            'leads': 'lead', 'leading': 'lead',
            'understands': 'understand', 'understanding': 'understand',
            'watches': 'watch', 'watched': 'watch', 'watching': 'watch',
            'creates': 'create', 'created': 'create', 'creating': 'create',
            'carries': 'carry', 'carried': 'carry', 'carrying': 'carry',
            'studies': 'study', 'studied': 'study', 'studying': 'study',
            'provides': 'provide', 'provided': 'provide', 'providing': 'provide',
            'helps': 'help', 'helped': 'help', 'helping': 'help',
            'needs': 'need', 'needed': 'need', 'needing': 'need',
            'feels': 'feel', 'feeling': 'feel',
            'becomes': 'become', 'becoming': 'become',
            'leaves': 'leave', 'leaving': 'leave',
            'brings': 'bring', 'bringing': 'bring',
            'begins': 'begin',
            'keeps': 'keep', 'keeping': 'keep',
            'holds': 'hold', 'holding': 'hold',
            'writes': 'write', 'writing': 'write',
            'stands': 'stand', 'standing': 'stand',
            'hears': 'hear', 'hearing': 'hear',
            'lets': 'let',
            'means': 'mean', 'meaning': 'mean',
            'sets': 'set',
            'meets': 'meet', 'meeting': 'meet',
            'runs': 'run',
            'pays': 'pay', 'paying': 'pay',
            'sits': 'sit',
            'speaks': 'speak', 'speaking': 'speak',
            'lies': 'lie', 'lying': 'lie',
            'reads': 'read', 'reading': 'read',
            'grows': 'grow', 'growing': 'grow',
            'loses': 'lose', 'losing': 'lose',
            'falls': 'fall', 'falling': 'fall',
            'sends': 'send', 'sending': 'send',
            'builds': 'build', 'building': 'build',
            'draws': 'draw', 'drawing': 'draw',
            'breaks': 'break', 'breaking': 'break',
            'spends': 'spend', 'spending': 'spend',
            'cuts': 'cut',
            'rises': 'rise', 'rising': 'rise',
            'drives': 'drive', 'driving': 'drive',
            'buys': 'buy', 'buying': 'buy',
            'wears': 'wear', 'wearing': 'wear',
            'chooses': 'choose', 'choosing': 'choose',
            'seeks': 'seek', 'seeking': 'seek',
            'throws': 'throw', 'throwing': 'throw',
            'catches': 'catch', 'catching': 'catch',
            'deals': 'deal', 'dealing': 'deal',
            'wins': 'win',
            'forgets': 'forget', 'forgetting': 'forget',
            'hangs': 'hang', 'hanging': 'hang',
            'strikes': 'strike', 'striking': 'strike',
            'shoots': 'shoot', 'shooting': 'shoot',
            'rides': 'ride', 'riding': 'ride',
            'sells': 'sell', 'selling': 'sell',
            'shakes': 'shake', 'shaking': 'shake',
            'sings': 'sing', 'singing': 'sing',
            'flies': 'fly',
            'hides': 'hide', 'hiding': 'hide',
        }
        
        def lemmatize_word(word):
            word_lower = word.lower()
            # Check if word is in dictionary
            if word_lower in lemma_dict:
                return lemma_dict[word_lower]
            
            # Handle regular plurals
            if word_lower.endswith('ies') and len(word_lower) > 4:
                return word_lower[:-3] + 'y'
            elif word_lower.endswith('es') and len(word_lower) > 3:
                return word_lower[:-2]
            elif word_lower.endswith('s') and len(word_lower) > 2 and not word_lower.endswith('ss'):
                return word_lower[:-1]
            
            return word_lower
        
        for col in columns:
            if col in df.columns:
                def lemmatize_tokens(tokens):
                    # If tokens is a list, lemmatize each word
                    if isinstance(tokens, list):
                        return [lemmatize_word(word) for word in tokens]
                    # If it's a string, split first, then lemmatize
                    elif isinstance(tokens, str):
                        words = tokens.split()
                        return [lemmatize_word(word) for word in words]
                    else:
                        return tokens
                
                df[col] = df[col].apply(lemmatize_tokens)
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully applied lemmatization to {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error applying lemmatization: {str(e)}'}), 400

@app.route('/handle_negation', methods=['POST'])
def handle_negation():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        # Negation words that flip sentiment
        negation_words = {
            'not', 'no', 'never', 'neither', 'nobody', 'nowhere', 'nothing',
            'none', 'nor', 'cannot', 'cant', 'dont', 'doesnt', 'didnt',
            'wont', 'wouldnt', 'shouldnt', 'couldnt', 'isnt', 'arent',
            'wasnt', 'werent', 'hasnt', 'havent', 'hadnt', 'without'
        }
        
        def handle_negations(tokens):
            if isinstance(tokens, list):
                result = []
                i = 0
                while i < len(tokens):
                    word = tokens[i].lower() if isinstance(tokens[i], str) else str(tokens[i])
                    
                    # Check if current word is a negation word
                    if word in negation_words:
                        # Check if there's a next word
                        if i + 1 < len(tokens):
                            next_word = tokens[i + 1] if isinstance(tokens[i + 1], str) else str(tokens[i + 1])
                            # Combine negation with next word using underscore
                            combined = f"{word}_{next_word}"
                            result.append(combined)
                            i += 2  # Skip the next word as it's already combined
                        else:
                            result.append(word)
                            i += 1
                    else:
                        result.append(tokens[i])
                        i += 1
                
                return result
            
            elif isinstance(tokens, str):
                # If it's a string, split, process, and return as list
                words = tokens.split()
                result = []
                i = 0
                while i < len(words):
                    word = words[i].lower()
                    
                    if word in negation_words:
                        if i + 1 < len(words):
                            next_word = words[i + 1]
                            combined = f"{word}_{next_word}"
                            result.append(combined)
                            i += 2
                        else:
                            result.append(word)
                            i += 1
                    else:
                        result.append(words[i])
                        i += 1
                
                return result
            
            else:
                return tokens
        
        for col in columns:
            if col in df.columns:
                df[col] = df[col].apply(handle_negations)
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully handled negations in {len(columns)} column(s)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error handling negation: {str(e)}'}), 400

@app.route('/remove_repeated_chars', methods=['POST'])
def remove_repeated_chars():
    if 'df' not in uploaded_data:
        return jsonify({'error': 'No dataset uploaded'}), 400
    
    data = request.json
    columns = data.get('columns', [])
    max_repeats = data.get('max_repeats', 2)  # Default to 2 repeated characters max
    
    if not columns:
        return jsonify({'error': 'No columns selected'}), 400
    
    df = uploaded_data['df']
    
    try:
        import re
        
        def remove_repeats(text, max_repeats=2):
            """
            Remove repeated characters beyond max_repeats.
            Example: "sooooo" -> "soo" (if max_repeats=2)
            """
            if not isinstance(text, str):
                return text
            
            # Pattern matches any character repeated more than max_repeats times
            # and replaces it with max_repeats occurrences
            pattern = r'(.)\1{' + str(max_repeats) + r',}'
            result = re.sub(pattern, r'\1' * max_repeats, text)
            return result
        
        for col in columns:
            if col in df.columns:
                def process_text(tokens):
                    # If tokens is a list, process each word
                    if isinstance(tokens, list):
                        return [remove_repeats(word, max_repeats) for word in tokens]
                    # If it's a string, process the whole string
                    elif isinstance(tokens, str):
                        # Check if it's a space-separated string (tokenized) or regular text
                        if ' ' in tokens or len(tokens.split()) > 1:
                            words = tokens.split()
                            return [remove_repeats(word, max_repeats) for word in words]
                        else:
                            return remove_repeats(tokens, max_repeats)
                    else:
                        return tokens
                
                df[col] = df[col].apply(process_text)
        
        # Update the stored dataframe
        uploaded_data['df'] = df
        
        # Return preview of first 5 rows
        head_data = df.head(5)
        head_dict = head_data.to_dict('records')
        
        return jsonify({
            'success': True,
            'message': f'Successfully removed repeated characters from {len(columns)} column(s) (max {max_repeats} repeats)',
            'columns': df.columns.tolist(),
            'data': head_dict,
            'processed_columns': columns
        })
    except Exception as e:
        return jsonify({'error': f'Error removing repeated characters: {str(e)}'}), 400

if __name__ == '__main__':
    app.run(debug=True)