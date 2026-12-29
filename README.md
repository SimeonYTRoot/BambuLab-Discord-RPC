# BambuLab-Discord-RPC
Displays your Bambu Lab 3D print status as a Discord Rich Presence activity - including job name and progress.

![Example RPC Preview Image](example.png)

# Setup
1. clone the repository: `git clone https://github.com/SimeonYTRoot/BambuLab-Discord-RPC.git`
2. enter the folder: `cd BambuLab-Discord-RPC`
3. create a virtual environment (recommended): `python -m venv venv`
4. enter the environment:
- Linux: `source venv/bin/activate`
- Windows: `venv\Scripts\activate`
5. install the requirements:
- normal pip: `pip install -r requirements.txt`
- uv pip (is faster for installing, but requires <https://github.com/astral-sh/uv.git>): `uv pip install -r requirements.txt`
6. Open `config.jsonc` and replace the placeholder values with your own configuration details!
7. run: `python main.py`
