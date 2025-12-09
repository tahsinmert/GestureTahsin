#!/bin/bash

echo "╔════════════════════════════════════════════════════════╗"
echo "║  GestureTahsin                                        ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
echo "Select mode:"
echo ""
echo "1) 🖥️  GUI Control Panel (RECOMMENDED)"
echo "2) 🚀 Advanced Controller (Command Line)"
echo ""
read -p "Your choice (1-2): " choice

# Activate conda environment
source $(conda info --base)/etc/profile.d/conda.sh
conda activate gesture_control

# Run based on selection
case "$choice" in
    1)
        echo ""
        echo "🖥️  Starting GUI Control Panel..."
        echo ""
        python gui_controller.py
        ;;
    2)
        echo ""
        echo "🚀 Starting Advanced Controller..."
        echo ""
        python advanced_gesture_controller.py
        ;;
    *)
        echo ""
        echo "⚠️  Invalid choice. Starting GUI..."
        echo ""
        python gui_controller.py
        ;;
esac

