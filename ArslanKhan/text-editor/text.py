import tkinter as tk
from tkinter import filedialog, Menu, simpledialog, colorchooser

root = tk.Tk()
root.title("Advanced Text Editor")
root.geometry("800x600")

text_area = tk.Text(root, undo=True)
text_area.pack(expand=True, fill="both")

status_bar = tk.Label(root, text="Ready", anchor="w")
status_bar.pack(fill="x", side="bottom")

current_file = None  # Track the current file path for saving

def open_file():
    global current_file
    file_path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
    if file_path:
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                text_area.delete("1.0", tk.END)
                text_area.insert(tk.END, file.read())
            current_file = file_path
            root.title(f"{file_path} - Advanced Text Editor")
        except Exception as e:
            print(f"Error opening file: {e}")

def save_file():
    global current_file
    if current_file:
        try:
            with open(current_file, "w", encoding="utf-8") as file:
                file.write(text_area.get("1.0", tk.END))
        except Exception as e:
            print(f"Error saving file: {e}")
    else:
        save_as_file()

def save_as_file():
    global current_file
    file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
    if file_path:
        try:
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(text_area.get("1.0", tk.END))
            current_file = file_path
            root.title(f"{file_path} - Advanced Text Editor")
        except Exception as e:
            print(f"Error saving file: {e}")

def change_font_family(family):
    current_font = text_area.cget("font")
    size = current_font.split()[1] if len(current_font.split()) > 1 else 12
    text_area.config(font=(family, size))

def change_font_size(size):
    current_font = text_area.cget("font")
    family = current_font.split()[0] if len(current_font.split()) > 0 else "Arial"
    text_area.config(font=(family, size))

def change_text_color():
    color = colorchooser.askcolor(title="Choose Text Color")[1]
    if color:
        text_area.config(fg=color)

def change_bg_color():
    color = colorchooser.askcolor(title="Choose Background Color")[1]
    if color:
        text_area.config(bg=color)

def highlight_syntax(event=None):
    text_area.tag_remove("keyword", "1.0", tk.END)
    keywords = ["def", "return", "import", "class", "if", "else", "for", "while"]
    for kw in keywords:
        start_idx = "1.0"
        while True:
            start_idx = text_area.search(kw, start_idx, nocase=0, stopindex=tk.END)
            if not start_idx:
                break
            end_idx = f"{start_idx}+{len(kw)}c"
            text_area.tag_add("keyword", start_idx, end_idx)
            start_idx = end_idx
    text_area.tag_config("keyword", foreground="blue")

def undo():
    try:
        text_area.edit_undo()
    except tk.TclError:
        pass

def redo():
    try:
        text_area.edit_redo()
    except tk.TclError:
        pass

def update_status(event=None):
    content = text_area.get("1.0", tk.END)
    word_count = len(content.split())
    status_bar.config(text=f"Words: {word_count}")

def find_text():
    search_term = simpledialog.askstring("Find", "Enter text to find:")
    if search_term:
        start_idx = text_area.search(search_term, "1.0", stopindex=tk.END)
        if start_idx:
            end_idx = f"{start_idx}+{len(search_term)}c"
            text_area.tag_add("search", start_idx, end_idx)
            text_area.tag_config("search", background="yellow")
            text_area.see(start_idx)

def toggle_theme():
    if text_area.cget("bg") == "white":
        text_area.config(bg="black", fg="white")
    else:
        text_area.config(bg="white", fg="black")

# Menu setup
menu = Menu(root)
root.config(menu=menu)

file_menu = Menu(menu, tearoff=0)
menu.add_cascade(label="File", menu=file_menu)
file_menu.add_command(label="Open", command=open_file)
file_menu.add_command(label="Save", command=save_file)
file_menu.add_command(label="Save As", command=save_as_file)
file_menu.add_separator()
file_menu.add_command(label="Exit", command=root.quit)

edit_menu = Menu(menu, tearoff=0)
menu.add_cascade(label="Edit", menu=edit_menu)
edit_menu.add_command(label="Undo", command=undo)
edit_menu.add_command(label="Redo", command=redo)

format_menu = Menu(menu, tearoff=0)
menu.add_cascade(label="Format", menu=format_menu)

# Font family submenu
font_family_menu = Menu(format_menu, tearoff=0)
format_menu.add_cascade(label="Font Family", menu=font_family_menu)
font_families = ["Arial", "Courier", "Times New Roman", "Verdana"]
for family in font_families:
    font_family_menu.add_command(label=family, command=lambda f=family: change_font_family(f))

# Font size submenu
font_size_menu = Menu(format_menu, tearoff=0)
format_menu.add_cascade(label="Font Size", menu=font_size_menu)
font_sizes = [8, 10, 12, 14, 16, 18, 20]
for size in font_sizes:
    font_size_menu.add_command(label=str(size), command=lambda s=size: change_font_size(s))

format_menu.add_command(label="Text Color", command=change_text_color)
format_menu.add_command(label="Background Color", command=change_bg_color)
format_menu.add_command(label="Toggle Theme", command=toggle_theme)

tools_menu = Menu(menu, tearoff=0)
menu.add_cascade(label="Tools", menu=tools_menu)
tools_menu.add_command(label="Highlight Syntax", command=highlight_syntax)
tools_menu.add_command(label="Find", command=find_text)

# Bindings
text_area.bind("<KeyRelease>", highlight_syntax)
text_area.bind("<KeyRelease>", update_status, add=True)
root.bind("<Control-z>", lambda event: undo())
root.bind("<Control-y>", lambda event: redo())

root.mainloop()