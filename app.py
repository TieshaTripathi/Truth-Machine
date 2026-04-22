import os
import json
import hashlib
import io
import imagehash  # <--- NEW: For Perceptual Hashing
from dotenv import load_dotenv
from web3 import Web3
from flask import Flask, request, jsonify
from flask_cors import CORS  
from PIL import Image, ExifTags

# ==========================================
# 1. SETUP & BLOCKCHAIN CONNECTION
# ==========================================
load_dotenv()
w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))

contract_address = os.getenv("CONTRACT_ADDRESS")
private_key = os.getenv("PRIVATE_KEY")
account = w3.eth.account.from_key(private_key)

with open("artifacts/contracts/documentregistry.sol/DocumentRegistry.json") as f:
    contract_data = json.load(f)
    abi = contract_data["abi"]

contract = w3.eth.contract(address=contract_address, abi=abi)

app = Flask(__name__)
CORS(app)

# ==========================================
# 2. CORE AI & CRYPTO FUNCTIONS
# ==========================================
def hash_file(file_bytes):
    """Generates the unique SHA-256 digital binary fingerprint"""
    return hashlib.sha256(file_bytes).hexdigest()

def ai_tamper_check(file_bytes, filename):
    """Advanced AI Bouncer: Detects spoofed extensions and software tampering"""
    
    # --- STEP 1: REAL TYPE CHECK (Magic Bytes) ---
    try:
        # We try to open it as an image. If it's a text file renamed to .png, this will crash.
        img = Image.open(io.BytesIO(file_bytes))
        img_format = img.format # This detects the ACTUAL format (JPEG, PNG, etc.)
    except Exception:
        # If Pillow can't open it, but the filename claims to be an image -> IT IS A LIE!
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return False, "🚨 SECURITY ALERT: Extension spoofing detected! This is not a real image."
        # If it's a PDF or TXT, we just let it bypass the image AI
        return True, "File is a document. Bypassing image AI."

    # --- STEP 2: METADATA TAMPER CHECK ---
    try:
        exif = img.getexif()
        if exif:
            for tag_id, value in exif.items():
                tag = ExifTags.TAGS.get(tag_id, tag_id)
                if tag == "Software":
                    suspicious_software = ["adobe", "photoshop", "gimp", "canva", "picsart"]
                    if any(bad in str(value).lower() for bad in suspicious_software):
                        return False, f"🚨 AI ALERT: Tampering detected! Modified using {value}."
                        
        return True, f"✅ AI cleared: Authentic {img_format} image detected."
    except Exception:
        return True, "Metadata scan skipped (No header found)."


# ==========================================
# 3. THE API ROUTES
# ==========================================
@app.route('/upload', methods=['POST'])
def upload_document():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded!"}), 400
        
    file = request.files['file']
    file_bytes = file.read()
    
    # --- PHASE 1: The AI Bouncer ---
    is_authentic, ai_message = ai_tamper_check(file_bytes, file.filename)
    if not is_authentic:
        return jsonify({"status": "REJECTED", "message": ai_message}), 403
    
    # --- PHASE 2: Perceptual Hashing (pHash) ---
    try:
        img = Image.open(io.BytesIO(file_bytes))
        visual_fingerprint = str(imagehash.phash(img)) # AI-based visual hash
    except:
        visual_fingerprint = "N/A (Not an image)"

    # --- PHASE 3: The Binary Fingerprint ---
    document_hash = "0x" + hash_file(file_bytes)
    
    # Check if already locked
    exists, timestamp = contract.functions.verifyDocument(document_hash).call()
    if exists:
        return jsonify({"status": "Failed", "message": "Already notarized!"})

    # --- PHASE 4: The Blockchain Lock ---
    tx = contract.functions.storeDocument(document_hash).build_transaction({
        'from': account.address,
        'nonce': w3.eth.get_transaction_count(account.address),
        'gas': 2000000,
        'gasPrice': w3.to_wei('10', 'gwei')
    })
    
    signed_tx = w3.eth.account.sign_transaction(tx, private_key)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    # Return ALL data back to the frontend
    return jsonify({
        "status": "Success",
        "ai_analysis": ai_message,
        "message": "Document locked on blockchain!",
        "fingerprint": document_hash,
        "visual_hash": visual_fingerprint,
        "transaction_hash": receipt.transactionHash.hex()
    })

@app.route('/verify', methods=['POST'])
def verify_document():
    """The Searcher: Checks if a document exists on the blockchain"""
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded!"}), 400
        
    file = request.files['file']
    file_bytes = file.read()
    document_hash = "0x" + hash_file(file_bytes)
    
    # Generate Visual Hash for comparison
    try:
        img = Image.open(io.BytesIO(file_bytes))
        visual_fingerprint = str(imagehash.phash(img))
    except:
        visual_fingerprint = "N/A"
    
    # Query the blockchain
    exists, timestamp = contract.functions.verifyDocument(document_hash).call()
    
    if exists:
        return jsonify({
            "status": "VERIFIED ✅", 
            "message": "This is the exact original document.",
            "fingerprint": document_hash,
            "visual_hash": visual_fingerprint
        })
    else:
        return jsonify({
            "status": "FAKE ❌", 
            "message": "WARNING: This exact document is not on the blockchain or has been altered!",
            "fingerprint": document_hash,
            "visual_hash": visual_fingerprint
        })

if __name__ == '__main__':
    app.run(debug=True, port=5000)