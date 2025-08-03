import tkinter as tk
from tkinter import messagebox, filedialog
import sqlite3
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import pytesseract
import re
import matplotlib.pyplot as plt
from collections import Counter
import os
import fitz  

TESSERACT_PATH = r"C:\Users\purnima.mishra\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"

if not os.path.exists(TESSERACT_PATH):
    tk.Tk().withdraw()
    messagebox.showerror("Tesseract Not Found", f"Tesseract was not found at:\n{TESSERACT_PATH}")
    exit(1)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

conn = sqlite3.connect('emails.db')
c = conn.cursor()
c.execute('CREATE TABLE IF NOT EXISTS emails (id INTEGER PRIMARY KEY, email TEXT UNIQUE)')
conn.commit()

root = tk.Tk()
root.title("Email Organization Analyzer")

email_var = tk.StringVar()

def add_email():
    global c
    email = email_var.get().strip()
    if re.match(r"[^@]+@[^@]+\.[^@]+", email):
        try:
            c.execute("INSERT INTO emails (email) VALUES (?)", (email,))
            conn.commit()
            messagebox.showinfo("Success", f"Added {email}")
            email_var.set("")
            refresh_list()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Email already exists")
    else:
        messagebox.showerror("Invalid", "Please enter a valid email.")

def export_pdf():
    global c
    c.execute("SELECT email FROM emails")
    emails = [row[0] for row in c.fetchall()]
    if not emails:
        messagebox.showwarning("No Emails", "No emails to export!")
        return

    images = []
    for i, email in enumerate(emails):
        img = Image.new('RGB', (600, 60), color=(255,255,255))
        d = ImageDraw.Draw(img)
        font = ImageFont.load_default()
        d.text((10,20), email, font=font, fill=(0,0,0))
        fname = f"temp_{i}.png"
        img.save(fname)
        images.append(fname)

    pdf_file = filedialog.asksaveasfilename(title="Save PDF", defaultextension=".pdf", filetypes=[("PDF Files","*.pdf")])
    if pdf_file:
        pdf_canvas = canvas.Canvas(pdf_file, pagesize=A4)
        y = A4[1] - 80
        for img_file in images:
            pdf_canvas.drawImage(img_file, 60, y, width=400, height=40)
            y -= 60
            if y < 80:
                pdf_canvas.showPage()
                y = A4[1] - 80
            os.remove(img_file)
        pdf_canvas.save()
        messagebox.showinfo("Exported", f"PDF saved as {pdf_file}")

def refresh_list():
    global c
    emails_box.delete(0, tk.END)
    c.execute("SELECT email FROM emails")
    for row in c.fetchall():
        emails_box.insert(tk.END, row[0])

def analyze_pdf():
    pdf_file = filedialog.askopenfilename(title="Open PDF", filetypes=[("PDF Files", "*.pdf")])
    if not pdf_file:
        return

    doc = fitz.open(pdf_file)
    extracted_text = ""
    custom_oem_psm_config = r'--oem 3 --psm 6'

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)

        matrix = fitz.Matrix(2, 2)
        pix = page.get_pixmap(matrix=matrix)

        img_path = f"page_{page_num}.png"
        pix.save(img_path)

        img_preview = Image.open(img_path)
        img_preview.show()  
        try:
            text = pytesseract.image_to_string(img_preview, config=custom_oem_psm_config)
            print(f"\n--- OCR Output Page {page_num+1} ---\n{text}\n")
            extracted_text += text + "\n"
        except Exception as e:
            messagebox.showerror("OCR Error", f"Failed to run Tesseract OCR.\n{str(e)}")
            return
        finally:
            if os.path.exists(img_path):
                os.remove(img_path)

    emails = re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", extracted_text)
    domains = [e.split('@')[1] for e in emails]
    freq = Counter(domains)

    out = "\n".join([f"{dom}: {cnt}" for dom, cnt in freq.items()])
    messagebox.showinfo("Domain Counts", out if out else "No domains found in PDF")

    if freq:
        plt.figure(figsize=(6,4))
        plt.bar(freq.keys(), freq.values())
        plt.ylabel("Count")
        plt.xticks(rotation=15)
        plt.title("Email Domain Frequency")
        plt.tight_layout()
        plt.show()

frame1 = tk.Frame(root)
frame1.pack(padx=10,pady=10)
tk.Label(frame1, text="Enter email: ").pack(side=tk.LEFT)
tk.Entry(frame1, textvariable=email_var, width=30).pack(side=tk.LEFT)
tk.Button(frame1, text="Add Email", command=add_email).pack(side=tk.LEFT, padx=5)

tk.Label(root, text="Stored emails:").pack()
emails_box = tk.Listbox(root, width=50, height=10)
emails_box.pack(padx=10, pady=5)
refresh_list()

frame2 = tk.Frame(root)
frame2.pack(pady=10)
tk.Button(frame2, text="Export as PDF", command=export_pdf, width=20).pack(side=tk.LEFT, padx=5)
tk.Button(frame2, text="Analyze PDF (OCR)", command=analyze_pdf, width=20).pack(side=tk.LEFT, padx=5)

root.mainloop()
