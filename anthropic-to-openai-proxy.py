#!/usr/bin/env python3
"""
Proxy server that converts Anthropic API calls to OpenAI format for LM Studio.
This allows Claude Code to work with LM Studio.

Usage:
    python3 anthropic-to-openai-proxy.py

Then configure Claude Code to use: http://localhost:8000
"""

from flask import Flask, request, jsonify, Response
import requests
import json
import os
import time
from typing import Dict, Any, Generator

app = Flask(__name__)

# Configuration
# LMSTUDIO_URL can be overridden via env var (useful for WSL where LM Studio runs on Windows host)
LMSTUDIO_URL = os.environ.get("LMSTUDIO_URL", "http://127.0.0.1:1234/v1")
LMSTUDIO_MODEL = os.environ.get("LMSTUDIO_MODEL", "local-model")  # Change this to match your LM Studio model name

def convert_anthropic_to_openai(anthropic_request: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Anthropic API request format to OpenAI format."""
    
    # Extract messages from Anthropic format
    messages = []
    
    # Handle system message
    if "system" in anthropic_request:
        system_content = anthropic_request["system"]
        if isinstance(system_content, list):
            # Join multiple system messages
            system_text = "\n".join([
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in system_content
            ])
        else:
            system_text = system_content
        
        messages.append({
            "role": "system",
            "content": system_text
        })
    
    # Convert Anthropic messages to OpenAI format
    for msg in anthropic_request.get("messages", []):
        role = msg.get("role")
        content = msg.get("content")
        
        # Handle content that might be a list or string
        if isinstance(content, list):
            # Extract text from content blocks
            text_parts = []
            for block in content:
                if isinstance(block, dict):
                    if block.get("type") == "text":
                        text_parts.append(block.get("text", ""))
                    elif block.get("type") == "tool_use":
                        # Skip tool use blocks for now
                        pass
                else:
                    text_parts.append(str(block))
            content = "\n".join(text_parts)
        
        messages.append({
            "role": role,
            "content": content
        })
    
    # Build OpenAI request
    openai_request = {
        "model": LMSTUDIO_MODEL,
        "messages": messages,
        "temperature": anthropic_request.get("temperature", 1.0),
        "max_tokens": anthropic_request.get("max_tokens", 4096),
        "stream": anthropic_request.get("stream", False)
    }
    
    # Add top_p if present
    if "top_p" in anthropic_request:
        openai_request["top_p"] = anthropic_request["top_p"]
    
    return openai_request


def convert_openai_to_anthropic_streaming(openai_stream: Generator) -> Generator[str, None, None]:
    """Convert OpenAI streaming response to Anthropic format."""
    
    message_id = f"msg_{int(time.time() * 1000)}"
    
    # Send message_start event
    yield f"event: message_start\n"
    yield f"data: {json.dumps({'type': 'message_start', 'message': {'id': message_id, 'type': 'message', 'role': 'assistant', 'content': [], 'model': 'claude-sonnet-4-5-20250929', 'stop_reason': None}})}\n\n"
    
    # Send content_block_start
    yield f"event: content_block_start\n"
    yield f"data: {json.dumps({'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}})}\n\n"
    
    # Process stream
    for line in openai_stream:
        line = line.decode('utf-8').strip()
        if not line or line == "data: [DONE]":
            continue
        
        if line.startswith("data: "):
            try:
                data = json.loads(line[6:])
                delta = data.get("choices", [{}])[0].get("delta", {})
                content = delta.get("content", "")
                
                if content:
                    # Send content_block_delta
                    yield f"event: content_block_delta\n"
                    yield f"data: {json.dumps({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': content}})}\n\n"
            except json.JSONDecodeError:
                pass
    
    # Send content_block_stop
    yield f"event: content_block_stop\n"
    yield f"data: {json.dumps({'type': 'content_block_stop', 'index': 0})}\n\n"
    
    # Send message_delta
    yield f"event: message_delta\n"
    yield f"data: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'output_tokens': 0}})}\n\n"
    
    # Send message_stop
    yield f"event: message_stop\n"
    yield f"data: {json.dumps({'type': 'message_stop'})}\n\n"


def convert_openai_to_anthropic(openai_response: Dict[str, Any]) -> Dict[str, Any]:
    """Convert OpenAI API response format to Anthropic format."""
    
    choice = openai_response.get("choices", [{}])[0]
    message = choice.get("message", {})
    content = message.get("content", "")
    
    return {
        "id": f"msg_{openai_response.get('id', 'unknown')}",
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": content
            }
        ],
        "model": "claude-sonnet-4-5-20250929",
        "stop_reason": "end_turn" if choice.get("finish_reason") == "stop" else choice.get("finish_reason"),
        "stop_sequence": None,
        "usage": {
            "input_tokens": openai_response.get("usage", {}).get("prompt_tokens", 0),
            "output_tokens": openai_response.get("usage", {}).get("completion_tokens", 0)
        }
    }


@app.route('/v1/messages', methods=['POST'])
def messages():
    """Handle Anthropic /v1/messages endpoint."""
    try:
        anthropic_request = request.json
        print(f"[PROXY] Received Anthropic request")
        
        # Convert to OpenAI format
        openai_request = convert_anthropic_to_openai(anthropic_request)
        print(f"[PROXY] Converted to OpenAI format")
        
        # Check if streaming is requested
        is_streaming = anthropic_request.get("stream", False)
        
        # Forward to LM Studio
        lmstudio_url = f"{LMSTUDIO_URL}/chat/completions"
        
        if is_streaming:
            print(f"[PROXY] Forwarding streaming request to LM Studio")
            # Handle streaming
            response = requests.post(
                lmstudio_url,
                json=openai_request,
                stream=True,
                headers={"Content-Type": "application/json"}
            )
            
            return Response(
                convert_openai_to_anthropic_streaming(response.iter_lines()),
                mimetype='text/event-stream'
            )
        else:
            print(f"[PROXY] Forwarding non-streaming request to LM Studio")
            # Handle non-streaming
            response = requests.post(
                lmstudio_url,
                json=openai_request,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code != 200:
                print(f"[PROXY] LM Studio error: {response.status_code}")
                return jsonify({"error": response.text}), response.status_code
            
            openai_response = response.json()
            anthropic_response = convert_openai_to_anthropic(openai_response)
            print(f"[PROXY] Successfully converted response")
            
            return jsonify(anthropic_response)
    
    except Exception as e:
        print(f"[PROXY] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/v1/messages/count_tokens', methods=['POST'])
def count_tokens():
    """Handle token counting endpoint (approximate)."""
    try:
        anthropic_request = request.json
        
        # Simple token estimation (rough approximation)
        # Count characters and divide by 4 (average tokens per character)
        text = json.dumps(anthropic_request)
        estimated_tokens = len(text) // 4
        
        return jsonify({
            "input_tokens": estimated_tokens
        })
    except Exception as e:
        print(f"[PROXY] Token count error: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/v1/complete', methods=['POST'])
def complete():
    """Handle legacy completion endpoint."""
    return messages()


@app.route('/api/event_logging/batch', methods=['POST'])
def event_logging():
    """Handle telemetry/logging requests (ignore them)."""
    return jsonify({"status": "ok"})


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "proxy": "anthropic-to-openai", "target": LMSTUDIO_URL})


if __name__ == '__main__':
    print("=" * 60)
    print("Anthropic-to-OpenAI Proxy Server for LM Studio")
    print("=" * 60)
    print(f"Proxy listening on: http://localhost:8000")
    print(f"Forwarding to: {LMSTUDIO_URL}")
    print(f"Using model: {LMSTUDIO_MODEL}")
    print()
    print("Configure Claude Code with:")
    print("  export ANTHROPIC_BASE_URL='http://localhost:8000'")
    print("  export ANTHROPIC_API_KEY='lm-studio'")
    print("=" * 60)
    print()
    
    app.run(host='0.0.0.0', port=8000, debug=False)