#!/bin/bash
# Setup script for Anthropic-to-OpenAI Proxy
# Compatible with macOS, Linux, and WSL (Windows Subsystem for Linux)

echo "========================================"
echo "Anthropic-to-OpenAI Proxy Setup"
echo "========================================"
echo

# Detect environment
IS_WSL=false
IS_MACOS=false

if [[ "$(uname)" == "Darwin" ]]; then
    IS_MACOS=true
elif grep -qi microsoft /proc/version 2>/dev/null; then
    IS_WSL=true
fi

if $IS_MACOS; then
    echo "🖥️  Detected: macOS"
elif $IS_WSL; then
    echo "🪟  Detected: WSL (Windows Subsystem for Linux)"
else
    echo "🐧  Detected: Linux"
fi
echo

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed."
    if $IS_WSL; then
        echo "   Run: sudo apt update && sudo apt install python3 python3-pip"
    fi
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"
echo

# Install dependencies
echo "📦 Installing required Python packages..."
pip3 install flask requests --break-system-packages 2>/dev/null || pip3 install flask requests
echo
echo "✅ Dependencies installed"
echo

# Ask for LM Studio model name
echo "📝 What is your LM Studio model name?"
echo "   (You can check this in LM Studio under the 'Local Server' tab)"
read -p "   Model name [default: local-model]: " MODEL_NAME
MODEL_NAME=${MODEL_NAME:-local-model}

# Update the proxy script with the model name
if $IS_MACOS; then
    sed -i '' "s/LMSTUDIO_MODEL = \"local-model\"/LMSTUDIO_MODEL = \"$MODEL_NAME\"/" anthropic-to-openai-proxy.py
else
    sed -i "s/LMSTUDIO_MODEL = \"local-model\"/LMSTUDIO_MODEL = \"$MODEL_NAME\"/" anthropic-to-openai-proxy.py
fi

echo
echo "✅ Proxy configured with model: $MODEL_NAME"
echo

# Determine Windows host IP if running in WSL
if $IS_WSL; then
    WINDOWS_HOST_IP=$(grep nameserver /etc/resolv.conf 2>/dev/null | awk '{print $2}' | head -1)
    if [ -z "$WINDOWS_HOST_IP" ]; then
        WINDOWS_HOST_IP="localhost"
    fi
    LMSTUDIO_URL="http://${WINDOWS_HOST_IP}:1234/v1"
    echo "🔍 Detected Windows host IP for LM Studio: $WINDOWS_HOST_IP"
    echo "   LM Studio URL will be: $LMSTUDIO_URL"
    echo
fi

# Detect which shell configs to update
SHELL_CONFIGS=()
[ -f "$HOME/.bashrc" ] && SHELL_CONFIGS+=("$HOME/.bashrc")
[ -f "$HOME/.zshrc" ] && SHELL_CONFIGS+=("$HOME/.zshrc")
# If neither exists, default to .bashrc
if [ ${#SHELL_CONFIGS[@]} -eq 0 ]; then
    SHELL_CONFIGS+=("$HOME/.bashrc")
fi

echo "🔧 Updating shell configuration..."

for CONFIG in "${SHELL_CONFIGS[@]}"; do
    # Remove old configuration
    if $IS_MACOS; then
        sed -i '' '/ANTHROPIC_BASE_URL/d' "$CONFIG"
        sed -i '' '/ANTHROPIC_API_KEY/d' "$CONFIG"
        [ $IS_WSL = true ] && sed -i '' '/LMSTUDIO_URL/d' "$CONFIG"
    else
        sed -i '/ANTHROPIC_BASE_URL/d' "$CONFIG"
        sed -i '/ANTHROPIC_API_KEY/d' "$CONFIG"
        $IS_WSL && sed -i '/LMSTUDIO_URL/d' "$CONFIG"
    fi

    # Add new configuration
    if $IS_WSL; then
        cat >> "$CONFIG" << EOF

# Claude Code with LM Studio proxy (WSL)
export LMSTUDIO_URL="$LMSTUDIO_URL"
export ANTHROPIC_BASE_URL="http://localhost:8000"
export ANTHROPIC_API_KEY="lm-studio"
EOF
    else
        cat >> "$CONFIG" << 'EOF'

# Claude Code with LM Studio proxy
export ANTHROPIC_BASE_URL="http://localhost:8000"
export ANTHROPIC_API_KEY="lm-studio"
EOF
    fi

    echo "   ✅ Updated: $CONFIG"
done
echo

# Create start-proxy.sh
cat > start-proxy.sh << 'STARTEOF'
#!/bin/bash
# Detect if running in WSL and set Windows host IP for LM Studio
if grep -qi microsoft /proc/version 2>/dev/null; then
    WINDOWS_HOST_IP=$(grep nameserver /etc/resolv.conf 2>/dev/null | awk '{print $2}' | head -1)
    if [ -n "$WINDOWS_HOST_IP" ]; then
        export LMSTUDIO_URL="http://${WINDOWS_HOST_IP}:1234/v1"
        echo "🪟  WSL mode: LM Studio URL set to $LMSTUDIO_URL"
    fi
fi

echo "Starting Anthropic-to-OpenAI Proxy..."
echo "Press Ctrl+C to stop"
echo
python3 anthropic-to-openai-proxy.py
STARTEOF

chmod +x start-proxy.sh

echo "========================================"
echo "✅ Setup Complete!"
echo "========================================"
echo
echo "Next steps:"
echo
if $IS_WSL; then
    echo "1. Make sure LM Studio is running on Windows with a model loaded"
    echo "   and the Local Server is started (port 1234)"
else
    echo "1. Make sure LM Studio is running with a model loaded"
fi
echo
echo "2. Start the proxy server:"
echo "   ./start-proxy.sh"
echo "   (Keep this terminal open)"
echo
echo "3. In a NEW terminal, reload your shell config:"
for CONFIG in "${SHELL_CONFIGS[@]}"; do
    echo "   source $CONFIG"
done
echo
echo "4. Test Claude Code:"
echo "   claude \"hello world\""
echo
echo "========================================"
echo
echo "🔧 Manual configuration (if needed):"
echo "   export ANTHROPIC_BASE_URL='http://localhost:8000'"
echo "   export ANTHROPIC_API_KEY='lm-studio'"
if $IS_WSL; then
    echo "   export LMSTUDIO_URL='http://${WINDOWS_HOST_IP}:1234/v1'"
fi
echo
