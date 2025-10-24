import tkinter as tk
from tkinter import ttk, messagebox
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import sqlite3
from database import create_database
import time
import imaplib
import email
from email.header import decode_header
from datetime import datetime, timedelta
from email.mime.base import MIMEBase
from email import encoders
from tkinter import filedialog
import os

# Veritabanını bir kerelik sıfırla
# create_database()

class MailGondericiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Gelişmiş Mail Gönderici")
        self.root.geometry("800x600")

        # Notebook (sekmeli arayüz) oluştur
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=5)
        
        # Ana sekmeleri oluştur
        self.mail_frame = ttk.Frame(self.notebook)
        self.templates_frame = ttk.Frame(self.notebook)
        self.groups_frame = ttk.Frame(self.notebook)
        self.settings_frame = ttk.Frame(self.notebook)
        self.reports_frame = ttk.Frame(self.notebook)
        
        self.notebook.add(self.mail_frame, text='Mail Gönder')
        self.notebook.add(self.templates_frame, text='Şablonlar')
        self.notebook.add(self.groups_frame, text='Gruplar')
        self.notebook.add(self.settings_frame, text='SMTP Ayarları')
        self.notebook.add(self.reports_frame, text='Raporlar')
        
        self.setup_mail_frame()
        self.setup_templates_frame()
        self.setup_groups_frame()
        self.setup_settings_frame()
        self.setup_reports_frame()
        
        # Verileri yükle
        self.load_smtp_settings()
        self.load_templates()
        self.load_groups()

    def setup_mail_frame(self):
        # SMTP Profili seçimi
        ttk.Label(self.mail_frame, text="SMTP Profili:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.smtp_var = tk.StringVar()
        self.smtp_combo = ttk.Combobox(self.mail_frame, textvariable=self.smtp_var)
        self.smtp_combo.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Şablon seçimi
        ttk.Label(self.mail_frame, text="Şablon:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.template_var = tk.StringVar()
        self.template_combo = ttk.Combobox(self.mail_frame, textvariable=self.template_var)
        self.template_combo.grid(row=1, column=1, sticky=tk.W, pady=5)
        self.template_combo.bind('<<ComboboxSelected>>', self.load_template)
        
        # Grup seçimi
        ttk.Label(self.mail_frame, text="Alıcı Grubu:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.group_var = tk.StringVar()
        self.group_combo = ttk.Combobox(self.mail_frame, textvariable=self.group_var)
        self.group_combo.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        # Konu
        ttk.Label(self.mail_frame, text="Konu:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.subject = ttk.Entry(self.mail_frame, width=60)
        self.subject.grid(row=3, column=1, columnspan=2, sticky=tk.W, pady=5)
        
        # İçerik
        ttk.Label(self.mail_frame, text="İçerik:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.content = tk.Text(self.mail_frame, width=60, height=10)
        self.content.grid(row=4, column=1, columnspan=2, sticky=tk.W, pady=5)
        
        # Ek Seç
        self.attachments = []  # Eklenen dosyaların yolunu tutacak liste

        def select_attachments():
            files = filedialog.askopenfilenames(title="Ek Seç", filetypes=[("Tüm Dosyalar", "*.*")])
            if files:
                self.attachments = list(files)
                self.attachment_label.config(text=", ".join([os.path.basename(f) for f in self.attachments]))

        ttk.Button(self.mail_frame, text="Ek Seç", command=select_attachments).grid(row=5, column=0, pady=5)
        self.attachment_label = ttk.Label(self.mail_frame, text="")
        self.attachment_label.grid(row=5, column=1, columnspan=2, sticky=tk.W)
        
        # Gönder butonu
        ttk.Button(self.mail_frame, text="Gönder", 
                  command=self.send_emails).grid(row=5, column=1, pady=10)
        
        # Refresh butonu ekle
        ttk.Button(self.mail_frame, text="Yenile", 
                  command=self.refresh_all).grid(row=0, column=2, pady=5)

    def setup_templates_frame(self):
        # Şablon listesi
        self.template_tree = ttk.Treeview(self.templates_frame, columns=('name', 'subject'), 
                                        show='headings')
        self.template_tree.heading('name', text='Şablon Adı')
        self.template_tree.heading('subject', text='Konu')
        self.template_tree.grid(row=0, column=0, columnspan=3, pady=5)
        
        # Şablon ekleme alanları
        ttk.Label(self.templates_frame, text="Şablon Adı:").grid(row=1, column=0, sticky=tk.W)
        self.template_name = ttk.Entry(self.templates_frame)
        self.template_name.grid(row=1, column=1, pady=5)
        
        ttk.Label(self.templates_frame, text="Konu:").grid(row=2, column=0, sticky=tk.W)
        self.template_subject = ttk.Entry(self.templates_frame)
        self.template_subject.grid(row=2, column=1, pady=5)
        
        ttk.Label(self.templates_frame, text="İçerik:").grid(row=3, column=0, sticky=tk.W)
        self.template_content = tk.Text(self.templates_frame, width=40, height=10)
        self.template_content.grid(row=3, column=1, pady=5)
        
        # HTML checkbox'ı
        self.is_html = tk.BooleanVar()
        ttk.Checkbutton(self.templates_frame, text="HTML İçerik", 
                       variable=self.is_html).grid(row=4, column=0, sticky=tk.W)
        
        # Butonlar
        ttk.Button(self.templates_frame, text="Ekle", 
                  command=self.add_template).grid(row=5, column=0, pady=5)
        ttk.Button(self.templates_frame, text="Sil", 
                  command=self.delete_template).grid(row=5, column=1, pady=5)
        
        # Refresh butonu ekle
        ttk.Button(self.templates_frame, text="Yenile", 
                  command=self.refresh_templates).grid(row=5, column=2, pady=5)

    def setup_groups_frame(self):
        # Sol frame (gruplar)
        left_frame = ttk.Frame(self.groups_frame)
        left_frame.grid(row=0, column=0, padx=5, sticky='ns')
        
        # Grup listesi
        self.group_tree = ttk.Treeview(left_frame, columns=('name',), show='headings')
        self.group_tree.heading('name', text='Grup Adı')
        self.group_tree.grid(row=0, column=0, columnspan=2, pady=5)
        
        # Grup işlem butonları
        button_frame = ttk.Frame(left_frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=5)
        
        ttk.Button(button_frame, text="Sil", 
                  command=self.delete_group).grid(row=0, column=0, padx=2)
        ttk.Button(button_frame, text="Düzenle", 
                  command=self.edit_group).grid(row=0, column=1, padx=2)
        
        # Grup ekleme
        ttk.Label(left_frame, text="Yeni Grup:").grid(row=2, column=0)
        self.new_group = ttk.Entry(left_frame)
        self.new_group.grid(row=2, column=1, pady=5)
        
        self.remove_after_send_var = tk.BooleanVar()
        ttk.Checkbutton(left_frame, text="Mail atınca üyeleri sil", variable=self.remove_after_send_var).grid(row=2, column=2, padx=5)
        
        ttk.Button(left_frame, text="Grup Ekle", 
                  command=self.add_group).grid(row=3, column=0, columnspan=2)
        
        # Sağ frame (grup üyeleri)
        right_frame = ttk.Frame(self.groups_frame)
        right_frame.grid(row=0, column=1, padx=5, sticky='ns')
        
        # Üye listesi için scrollbar ekle
        member_frame = ttk.Frame(right_frame)
        member_frame.grid(row=0, column=0, columnspan=3, pady=5)
        
        member_scroll = ttk.Scrollbar(member_frame)
        member_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.member_tree = ttk.Treeview(member_frame, columns=('email', 'name'), 
                                      show='headings',
                                      yscrollcommand=member_scroll.set)
        self.member_tree.heading('email', text='E-posta')
        self.member_tree.heading('name', text='İsim')
        self.member_tree.pack(side=tk.LEFT, fill=tk.BOTH)
        
        member_scroll.config(command=self.member_tree.yview)
        
        # Üye işlem butonları
        member_buttons_frame = ttk.Frame(right_frame)
        member_buttons_frame.grid(row=1, column=0, columnspan=3, pady=5)
        
        ttk.Button(member_buttons_frame, text="Seçili Üyeleri Sil",
                  command=self.delete_members).pack(side=tk.LEFT, padx=2)
        ttk.Button(member_buttons_frame, text="Tüm Üyeleri Sil",
                  command=self.delete_all_members).pack(side=tk.LEFT, padx=2)
        
        # Çoklu seçim için üye listesini yapılandır
        self.member_tree.config(selectmode='extended')
        
        # Toplu ekleme frame'i
        bulk_add_frame = ttk.LabelFrame(right_frame, text="Toplu Üye Ekle")
        bulk_add_frame.grid(row=2, column=0, columnspan=3, pady=5, sticky='ew')
        
        ttk.Label(bulk_add_frame, text="Her satıra bir e-posta gelecek şekilde yazın:").grid(
            row=0, column=0, columnspan=2, pady=2)
        
        self.bulk_emails = tk.Text(bulk_add_frame, width=40, height=5)
        self.bulk_emails.grid(row=1, column=0, columnspan=2, pady=2)
        
        ttk.Button(bulk_add_frame, text="Toplu Ekle", 
                  command=self.bulk_add_members).grid(row=2, column=0, pady=5)
        ttk.Button(bulk_add_frame, text="Yapıştır ve Temizle", 
                  command=self.paste_and_clean).grid(row=2, column=1, pady=5)
        
        self.group_tree.bind('<<TreeviewSelect>>', self.group_selected)
        
        # Refresh butonu ekle
        ttk.Button(button_frame, text="Yenile", 
                  command=self.refresh_groups).grid(row=0, column=2, padx=2)

    def setup_settings_frame(self):
        # SMTP ayarları listesi
        self.settings_tree = ttk.Treeview(self.settings_frame, 
                                        columns=('name', 'smtp_server', 'smtp_port', 
                                               'imap_server', 'imap_port', 'email', 
                                               'sender_name', 'batch_size', 'delay'),
                                        show='headings')
        
        # Sütun başlıkları
        self.settings_tree.heading('name', text='Profil Adı')
        self.settings_tree.heading('smtp_server', text='SMTP Sunucu')
        self.settings_tree.heading('smtp_port', text='SMTP Port')
        self.settings_tree.heading('imap_server', text='IMAP Sunucu')
        self.settings_tree.heading('imap_port', text='IMAP Port')
        self.settings_tree.heading('email', text='E-posta')
        self.settings_tree.heading('sender_name', text='Gönderici Adı')
        self.settings_tree.heading('batch_size', text='Batch Boyutu')
        self.settings_tree.heading('delay', text='Bekleme Süresi')
        
        # Sütun genişlikleri
        self.settings_tree.column('name', width=100)
        self.settings_tree.column('smtp_server', width=120)
        self.settings_tree.column('smtp_port', width=80)
        self.settings_tree.column('imap_server', width=120)
        self.settings_tree.column('imap_port', width=80)
        self.settings_tree.column('email', width=150)
        self.settings_tree.column('sender_name', width=120)
        self.settings_tree.column('batch_size', width=80)
        self.settings_tree.column('delay', width=100)
        
        self.settings_tree.grid(row=0, column=0, columnspan=3, pady=5)
        
        # Tıklama olayı ekle
        self.settings_tree.bind('<<TreeviewSelect>>', self.on_settings_select)

        # --- FORM ALANLARI ---
        labels = ['Profil Adı:', 'SMTP Sunucu:', 'SMTP Port:', 
                  'IMAP Sunucu:', 'IMAP Port:', 
                  'E-posta:', 'Şifre:', 
                  'Gönderici Adı:', 'Batch Boyutu:', 'Bekleme Süresi (sn):']
        
        default_values = {
            'SMTP Sunucu:': 'smtp.gmail.com',
            'SMTP Port:': '587',
            'IMAP Sunucu:': 'imap.gmail.com',
            'IMAP Port:': '993',
            'Batch Boyutu:': '100',
            'Bekleme Süresi (sn):': '60'
        }
        
        self.setting_entries = {}
        
        for i, label in enumerate(labels):
            ttk.Label(self.settings_frame, text=label).grid(row=i+1, column=0, sticky=tk.W)
            entry = ttk.Entry(self.settings_frame)
            if label == 'Şifre:':
                entry.config(show='*')
            if label in default_values:
                entry.insert(0, default_values[label])
            entry.grid(row=i+1, column=1, pady=2)
            self.setting_entries[label] = entry
        
        # Butonlar
        ttk.Button(self.settings_frame, text="Ekle/Güncelle", 
                  command=self.add_smtp_settings).grid(row=len(labels)+1, column=0, pady=5)
        ttk.Button(self.settings_frame, text="Sil", 
                  command=self.delete_smtp_settings).grid(row=len(labels)+1, column=1, pady=5)
        ttk.Button(self.settings_frame, text="Yenile", 
                  command=self.refresh_settings).grid(row=len(labels)+1, column=2, pady=5)

    def setup_reports_frame(self):
        # Üst frame (filtreler için)
        filter_frame = ttk.LabelFrame(self.reports_frame, text="Filtreler")
        filter_frame.pack(fill='x', padx=5, pady=5)
        
        # Tarih filtreleri
        ttk.Label(filter_frame, text="Başlangıç:").grid(row=0, column=0, padx=5, pady=5)
        self.start_date = ttk.Entry(filter_frame)
        self.start_date.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Bitiş:").grid(row=0, column=2, padx=5, pady=5)
        self.end_date = ttk.Entry(filter_frame)
        self.end_date.grid(row=0, column=3, padx=5, pady=5)
        
        # SMTP profili filtresi
        ttk.Label(filter_frame, text="SMTP Profili:").grid(row=1, column=0, padx=5, pady=5)
        self.filter_smtp = ttk.Combobox(filter_frame)
        self.filter_smtp.grid(row=1, column=1, padx=5, pady=5)
        
        # Grup filtresi
        ttk.Label(filter_frame, text="Grup:").grid(row=1, column=2, padx=5, pady=5)
        self.filter_group = ttk.Combobox(filter_frame)
        self.filter_group.grid(row=1, column=3, padx=5, pady=5)
        
        # Filtre butonları
        ttk.Button(filter_frame, text="Filtrele", 
                  command=self.filter_logs).grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(filter_frame, text="Filtreleri Temizle", 
                  command=self.clear_filters).grid(row=2, column=2, columnspan=2, pady=10)
        
        # Log listesi
        columns = ('tarih', 'profil', 'grup', 'sablon', 'alici', 'basarili', 'basarisiz', 'durum')
        self.log_tree = ttk.Treeview(self.reports_frame, columns=columns, show='headings')
        
        # Sütun başlıkları
        self.log_tree.heading('tarih', text='Tarih/Saat')
        self.log_tree.heading('profil', text='SMTP Profili')
        self.log_tree.heading('grup', text='Grup')
        self.log_tree.heading('sablon', text='Şablon')
        self.log_tree.heading('alici', text='Alıcı Sayısı')
        self.log_tree.heading('basarili', text='Başarılı')
        self.log_tree.heading('basarisiz', text='Başarısız')
        self.log_tree.heading('durum', text='Durum')
        
        # Sütun genişlikleri
        self.log_tree.column('tarih', width=150)
        self.log_tree.column('profil', width=100)
        self.log_tree.column('grup', width=100)
        self.log_tree.column('sablon', width=100)
        self.log_tree.column('alici', width=80)
        self.log_tree.column('basarili', width=80)
        self.log_tree.column('basarisiz', width=80)
        self.log_tree.column('durum', width=100)
        
        # Scrollbar ekle
        scrollbar = ttk.Scrollbar(self.reports_frame, orient='vertical', 
                                command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=scrollbar.set)
        
        # Yerleştir
        self.log_tree.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        scrollbar.pack(side='right', fill='y', pady=5)
        
        # Dışa aktarma butonu
        ttk.Button(self.reports_frame, text="Excel'e Aktar", 
                  command=self.export_logs).pack(pady=5)
        
        # Logları yükle
        self.load_logs()

        # SMTP profili ve grup filtrelerini doldur
        self.update_filter_combos()

    def update_filter_combos(self):
        """Filtre combobox'larını güncelle"""
        try:
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            
            # SMTP profilleri
            c.execute("SELECT DISTINCT name FROM smtp_settings")
            smtp_profiles = [row[0] for row in c.fetchall()]
            self.filter_smtp['values'] = smtp_profiles
            
            # Gruplar
            c.execute("SELECT DISTINCT name FROM mail_groups")
            groups = [row[0] for row in c.fetchall()]
            self.filter_group['values'] = groups
            
        except Exception as e:
            print(f"Filtre güncelleme hatası: {str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def load_smtp_settings(self):
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        
        # Ağacı temizle
        for item in self.settings_tree.get_children():
            self.settings_tree.delete(item)
            
        # Verileri yükle (şifreyi de çekiyoruz)
        c.execute("""SELECT name, smtp_server, smtp_port, 
                    imap_server, imap_port,
                    email, sender_name, 
                    batch_size, delay_seconds, password
                    FROM smtp_settings""")
        settings = c.fetchall()
        
        # Ağaca ekle (şifreyi tabloya eklemiyoruz)
        for setting in settings:
            self.settings_tree.insert('', 'end', values=setting[:-1])  # password hariç
        
        # Combobox'ı güncelle
        self.smtp_combo['values'] = [s[0] for s in settings]
        
        # Şifreleri bir sözlükte tut
        self._smtp_passwords = {s[0]: s[-1] for s in settings}
        
        conn.close()

    def load_templates(self):
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        c.execute("SELECT name, subject FROM templates")
        templates = c.fetchall()
        for template in templates:
            self.template_tree.insert('', 'end', values=template)
        self.template_combo['values'] = [t[0] for t in templates]
        conn.close()

    def load_groups(self):
        # Mevcut grupları temizle
        self.group_tree.delete(*self.group_tree.get_children())
        self.group_combo['values'] = []
        
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        c.execute("SELECT name FROM mail_groups")
        groups = c.fetchall()
        
        group_names = []
        for group in groups:
            self.group_tree.insert('', 'end', values=group)
            group_names.append(group[0])
            
        self.group_combo['values'] = group_names
        conn.close()

    def load_template(self, event=None):
        if self.template_var.get():
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            c.execute("""SELECT subject, content, is_html 
                        FROM templates WHERE name=?""", 
                     (self.template_var.get(),))
            template = c.fetchone()
            if template:
                self.subject.delete(0, tk.END)
                self.subject.insert(0, template[0])
                self.content.delete('1.0', tk.END)
                self.content.insert('1.0', template[1])
                self.is_html.set(template[2])  # HTML durumunu ayarla
            conn.close()

    def send_emails(self):
        total_count = 0
        success_count = 0
        failed_count = 0
        error_message = None
        
        try:
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            
            # SMTP ayarlarını al
            c.execute("""SELECT smtp_server, smtp_port, 
                           imap_server, imap_port,
                           email, password, 
                           batch_size, delay_seconds, sender_name
                    FROM smtp_settings WHERE name=?""", (self.smtp_var.get(),))
            smtp_settings = c.fetchone()
            
            if not smtp_settings:
                messagebox.showerror("Hata", "Lütfen SMTP profili seçin!")
                return
            
            # SMTP ayarlarını doğru veri tiplerine dönüştür
            smtp_server = str(smtp_settings[0])
            smtp_port = int(smtp_settings[1])
            imap_server = str(smtp_settings[2])
            imap_port = int(smtp_settings[3])
            email = str(smtp_settings[4])
            password = str(smtp_settings[5])
            batch_size = int(smtp_settings[6])
            delay_seconds = int(smtp_settings[7])
            sender_name = str(smtp_settings[8] or '')  # None olabilir
            
            # Grup üyelerini al
            c.execute("""SELECT email, name, custom_field1, custom_field2, custom_field3 
                        FROM group_members 
                        WHERE group_id=(SELECT id FROM mail_groups WHERE name=?)
                        AND is_active=1""", (self.group_var.get(),))
            recipients = c.fetchall()
            
            if not recipients:
                messagebox.showerror("Hata", "Seçili grupta aktif üye bulunamadı!")
                return
                
            total_count = len(recipients)
            
            # SMTP bağlantısını test et
            try:
                server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(email, password)
            except Exception as e:
                messagebox.showerror("SMTP Hatası", 
                    f"SMTP sunucusuna bağlanırken hata oluştu:\n{str(e)}")
                return
            
            # İlerleme penceresi oluştur
            progress_window = tk.Toplevel(self.root)
            progress_window.title("Gönderim Durumu")
            progress_window.geometry("300x150")
            
            progress_var = tk.DoubleVar()
            progress_bar = ttk.Progressbar(progress_window, 
                                         variable=progress_var, 
                                         maximum=total_count)
            progress_bar.pack(pady=10)
            
            status_label = ttk.Label(progress_window, text="Gönderiliyor...")
            status_label.pack(pady=5)
            
            # E-postaları gönder
            for i, recipient in enumerate(recipients):
                try:
                    msg = MIMEMultipart()
                    msg['From'] = f"{sender_name} <{email}>"
                    msg['To'] = recipient[0]
                    msg['Subject'] = self.subject.get()
                    msg['Message-ID'] = f"<{time.time()}@mail_sender>"

                    # Mail içeriğini ekle
                    body = self.content.get("1.0", tk.END)
                    replacements = {
                        "{isim}": recipient[1] or "",
                        "{email}": recipient[0],
                        "{ozel1}": recipient[2] or "",
                        "{ozel2}": recipient[3] or "",
                        "{ozel3}": recipient[4] or ""
                    }
                    for old, new in replacements.items():
                        body = body.replace(old, new)

                    # Metin ve HTML içeriği alternative olarak ekle
                    alt_part = MIMEMultipart('alternative')
                    text_part = MIMEText(body, 'plain', 'utf-8')
                    html_part = MIMEText(body, 'html', 'utf-8')
                    alt_part.attach(text_part)
                    alt_part.attach(html_part)
                    msg.attach(alt_part)

                    # Ekleri ekle
                    for file_path in getattr(self, 'attachments', []):
                        try:
                            with open(file_path, "rb") as f:
                                part = MIMEBase("application", "octet-stream")
                                part.set_payload(f.read())
                            encoders.encode_base64(part)
                            part.add_header(
                                "Content-Disposition",
                                f"attachment; filename={os.path.basename(file_path)}",
                            )
                            msg.attach(part)
                        except Exception as e:
                            messagebox.showwarning("Ek Hatası", f"{file_path} eklenirken hata oluştu: {str(e)}")
                    
                    # Mail göndermeyi dene
                    try:
                        server.send_message(msg)
                        success_count += 1
                        
                    except:
                        # Bağlantıyı yeniden kur ve tekrar dene
                        server.quit()
                        server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
                        server.ehlo()
                        server.starttls()
                        server.ehlo()
                        server.login(email, password)
                        server.send_message(msg)
                        success_count += 1
                    
                    # İlerleme çubuğunu güncelle
                    progress_var.set(i + 1)
                    status_label.config(text=f"Gönderilen: {i + 1}/{total_count}")
                    progress_window.update()
                    
                    # Batch kontrolü
                    if (i + 1) % batch_size == 0 and i + 1 < total_count:
                        status_label.config(text=f"Bekleniyor... {delay_seconds} saniye")
                        progress_window.update()
                        time.sleep(delay_seconds)
                        
                        # SMTP bağlantısını yenile
                        server.quit()
                        server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
                        server.ehlo()
                        server.starttls()
                        server.ehlo()
                        server.login(email, password)
                    
                except Exception as e:
                    failed_count += 1
                    continue
            
            try:
                server.quit()
            except:
                pass
                
            progress_window.destroy()
            
            # Sonuç mesajı
            message = f"Toplam: {total_count}\nBaşarılı: {success_count}\nBaşarısız: {failed_count}"
            messagebox.showinfo("Gönderim Tamamlandı", message)
            
            # Seçili grubun remove_after_send özelliğini kontrol et
            c.execute("SELECT id, remove_after_send FROM mail_groups WHERE name=?", (self.group_var.get(),))
            group_row = c.fetchone()
            if group_row and group_row[1] == 1:
                # Üyeleri sil
                c.execute("DELETE FROM group_members WHERE group_id=?", (group_row[0],))
                conn.commit()
            
        except Exception as e:
            error_message = str(e)
            messagebox.showerror("Hata", f"Bir hata oluştu: {error_message}")
        
        finally:
            # Her durumda log kaydı ekle
            try:
                conn = sqlite3.connect('mail_sender.db')
                c = conn.cursor()
                c.execute("""INSERT INTO mail_logs 
                            (smtp_profile, group_name, template_name, 
                             recipient_count, success_count, failed_count, 
                             status, error_message)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                         (self.smtp_var.get(), self.group_var.get(), 
                          self.template_var.get(), total_count, success_count, 
                          failed_count, 
                          "Tamamlandı" if success_count > 0 else "Hata",
                          error_message))
                conn.commit()
            except Exception as log_error:
                messagebox.showerror("Log Hatası", "Log kaydı oluşturulamadı!")
            finally:
                if 'conn' in locals():
                    conn.close()

    def add_template(self):
        name = self.template_name.get().strip()
        subject = self.template_subject.get().strip()
        content = self.template_content.get("1.0", tk.END).strip()
        is_html = self.is_html.get()
        
        if not all([name, subject, content]):
            messagebox.showwarning("Uyarı", "Lütfen tüm alanları doldurun!")
            return
            
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        
        try:
            # Aynı isimde şablon var mı kontrol et
            c.execute("SELECT id FROM templates WHERE name=?", (name,))
            if c.fetchone():
                messagebox.showwarning("Uyarı", "Bu isimde bir şablon zaten var!")
                return
            
            c.execute("""INSERT INTO templates (name, subject, content, is_html) 
                        VALUES (?, ?, ?, ?)""", (name, subject, content, is_html))
            conn.commit()
            
            # Formu temizle
            self.template_name.delete(0, tk.END)
            self.template_subject.delete(0, tk.END)
            self.template_content.delete("1.0", tk.END)
            self.is_html.set(False)
            
            # Listeyi yenile
            self.refresh_templates()
            messagebox.showinfo("Başarılı", "Şablon eklendi!")
            
        except Exception as e:
            messagebox.showerror("Hata", f"Şablon eklenirken hata oluştu: {str(e)}")
        finally:
            conn.close()

    def delete_template(self):
        selected = self.template_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen silinecek şablonu seçin!")
            return
            
        if messagebox.askyesno("Onay", "Seçili şablonu silmek istediğinizden emin misiniz?"):
            template_name = self.template_tree.item(selected[0])['values'][0]
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            c.execute("DELETE FROM templates WHERE name=?", (template_name,))
            conn.commit()
            conn.close()
            
            self.template_tree.delete(selected[0])
            self.load_templates()
            messagebox.showinfo("Başarılı", "Şablon silindi!")

    def add_group(self):
        group_name = self.new_group.get().strip()
        remove_after_send = 1 if self.remove_after_send_var.get() else 0
        if not group_name:
            messagebox.showwarning("Uyarı", "Grup adı boş olamaz!")
            return
            
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        
        # Aynı isimde grup var mı kontrol et
        c.execute("SELECT id FROM mail_groups WHERE name=?", (group_name,))
        if c.fetchone():
            messagebox.showwarning("Uyarı", "Bu isimde bir grup zaten var!")
            conn.close()
            return
            
        c.execute("INSERT INTO mail_groups (name, remove_after_send) VALUES (?, ?)", (group_name, remove_after_send))
        conn.commit()
        conn.close()
        
        self.group_tree.delete(*self.group_tree.get_children())
        self.load_groups()
        self.new_group.delete(0, tk.END)
        self.remove_after_send_var.set(False)
        messagebox.showinfo("Başarılı", "Grup eklendi!")

    def add_member(self):
        selected = self.group_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen bir grup seçin!")
            return
            
        email = self.new_email.get()
        name = self.new_name.get()
        group_name = self.group_tree.item(selected[0])['values'][0]
        
        if email:
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            c.execute("SELECT id FROM mail_groups WHERE name=?", (group_name,))
            group_id = c.fetchone()[0]
            
            c.execute("INSERT INTO group_members (group_id, email, name) VALUES (?, ?, ?)",
                     (group_id, email, name))
            conn.commit()
            conn.close()
            
            self.member_tree.insert('', 'end', values=(email, name))
            self.new_email.delete(0, tk.END)
            self.new_name.delete(0, tk.END)
            messagebox.showinfo("Başarılı", "Üye eklendi!")

    def add_smtp_settings(self):
        # Tüm değerleri al
        values = {key: entry.get().strip() for key, entry in self.setting_entries.items()}
        
        # Zorunlu alanları kontrol et
        required = ['Profil Adı:', 'SMTP Sunucu:', 'SMTP Port:', 
                    'IMAP Sunucu:', 'IMAP Port:', 
                    'E-posta:', 'Şifre:']
        if not all(values[key] for key in required):
            messagebox.showwarning("Uyarı", "Lütfen zorunlu alanları doldurun!")
            return
            
        try:
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            
            # Aynı isimde profil var mı kontrol et
            c.execute("SELECT id FROM smtp_settings WHERE name=?", (values['Profil Adı:'],))
            existing = c.fetchone()
            
            if existing:
                # Güncelle
                c.execute("""UPDATE smtp_settings 
                           SET smtp_server=?, smtp_port=?, 
                               imap_server=?, imap_port=?,
                               email=?, password=?,
                               sender_name=?, batch_size=?, delay_seconds=?
                           WHERE name=?""", 
                        (values['SMTP Sunucu:'], values['SMTP Port:'],
                         values['IMAP Sunucu:'], values['IMAP Port:'],
                         values['E-posta:'], values['Şifre:'],
                         values['Gönderici Adı:'],
                         values['Batch Boyutu:'], values['Bekleme Süresi (sn):'],
                         values['Profil Adı:']))
                message = "SMTP/IMAP ayarları güncellendi!"
            else:
                # Yeni ekle
                c.execute("""INSERT INTO smtp_settings 
                           (name, smtp_server, smtp_port, 
                            imap_server, imap_port,
                            email, password, sender_name, 
                            batch_size, delay_seconds)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
                        (values['Profil Adı:'], 
                         values['SMTP Sunucu:'], 
                         int(values['SMTP Port:']),
                         values['IMAP Sunucu:'], 
                         int(values['IMAP Port:']),
                         values['E-posta:'], 
                         values['Şifre:'], 
                         values['Gönderici Adı:'],
                         int(values['Batch Boyutu:']), 
                         int(values['Bekleme Süresi (sn):'])))
                message = "SMTP/IMAP ayarları eklendi!"
            
            conn.commit()
            
            # Formu temizle
            for entry in self.setting_entries.values():
                entry.delete(0, tk.END)
            
            # Varsayılan değerleri tekrar set et
            self.setting_entries['Batch Boyutu:'].insert(0, '100')
            self.setting_entries['Bekleme Süresi (sn):'].insert(0, '60')
            
            # Listeyi yenile
            self.refresh_settings()
            messagebox.showinfo("Başarılı", message)
            
        except Exception as e:
            messagebox.showerror("Hata", f"Ayarlar kaydedilirken hata oluştu: {str(e)}")
        finally:
            conn.close()

    def delete_smtp_settings(self):
        selected = self.settings_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen silinecek profili seçin!")
            return
            
        if messagebox.askyesno("Onay", "Seçili profili silmek istediğinizden emin misiniz?"):
            profile_name = self.settings_tree.item(selected[0])['values'][0]
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            c.execute("DELETE FROM smtp_settings WHERE name=?", (profile_name,))
            conn.commit()
            conn.close()
            
            self.settings_tree.delete(selected[0])
            self.load_smtp_settings()
            messagebox.showinfo("Başarılı", "Profil silindi!")

    def group_selected(self, event):
        selected = self.group_tree.selection()
        if selected:
            # Üye listesini temizle
            for item in self.member_tree.get_children():
                self.member_tree.delete(item)
                
            # Seçili grubun üyelerini yükle
            group_name = self.group_tree.item(selected[0])['values'][0]
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            c.execute("""SELECT email, name FROM group_members 
                        WHERE group_id=(SELECT id FROM mail_groups WHERE name=?)""",
                     (group_name,))
            members = c.fetchall()
            conn.close()
            
            # Üyeleri listele
            for member in members:
                self.member_tree.insert('', 'end', values=member)

    def delete_group(self):
        selected = self.group_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen silinecek grubu seçin!")
            return
            
        group_name = self.group_tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Onay", f"{group_name} grubunu ve TÜM ÜYELERİNİ silmek istediğinizden emin misiniz?"):
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            
            # Önce grup ID'sini al
            c.execute("SELECT id FROM mail_groups WHERE name=?", (group_name,))
            group_id = c.fetchone()[0]
            
            # Grup üyelerini sil
            c.execute("DELETE FROM group_members WHERE group_id=?", (group_id,))
            
            # Grubu sil
            c.execute("DELETE FROM mail_groups WHERE id=?", (group_id,))
            
            conn.commit()
            conn.close()
            
            # Ağaçları ve combobox'ları temizle ve yeniden yükle
            self.group_tree.delete(*self.group_tree.get_children())
            self.member_tree.delete(*self.member_tree.get_children())
            self.load_groups()
            messagebox.showinfo("Başarılı", "Grup ve üyeleri silindi!")

    def edit_group(self):
        selected = self.group_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen düzenlenecek grubu seçin!")
            return
            
        group_name = self.group_tree.item(selected[0])['values'][0]
        
        # Düzenleme penceresi oluştur
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Grup Düzenle")
        edit_window.geometry("300x100")
        
        ttk.Label(edit_window, text="Grup Adı:").grid(row=0, column=0, padx=5, pady=5)
        entry = ttk.Entry(edit_window)
        entry.insert(0, group_name)
        entry.grid(row=0, column=1, padx=5, pady=5)
        
        def save_changes():
            new_name = entry.get().strip()
            if not new_name:
                messagebox.showwarning("Uyarı", "Grup adı boş olamaz!")
                return
                
            if new_name == group_name:
                edit_window.destroy()
                return
                
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            
            # Aynı isimde başka grup var mı kontrol et
            c.execute("SELECT id FROM mail_groups WHERE name=? AND name!=?", 
                     (new_name, group_name))
            if c.fetchone():
                messagebox.showwarning("Uyarı", "Bu isimde bir grup zaten var!")
                conn.close()
                return
                
            # Grup adını güncelle
            c.execute("UPDATE mail_groups SET name=? WHERE name=?", 
                     (new_name, group_name))
            conn.commit()
            conn.close()
            
            # Ağaçları ve combobox'ları temizle ve yeniden yükle
            self.group_tree.delete(*self.group_tree.get_children())
            self.load_groups()
            messagebox.showinfo("Başarılı", "Grup adı güncellendi!")
            edit_window.destroy()
        
        ttk.Button(edit_window, text="Kaydet", 
                  command=save_changes).grid(row=1, column=0, columnspan=2, pady=10)
        
        # Pencereyi modal yap (ana pencereye tıklanamaz)
        edit_window.transient(self.root)
        edit_window.grab_set()
        self.root.wait_window(edit_window)

    def refresh_all(self):
        """Tüm verileri yeniden yükle"""
        self.refresh_settings()
        self.refresh_templates()
        self.refresh_groups()
        self.update_filter_combos()
        self.load_logs()
        messagebox.showinfo("Başarılı", "Tüm veriler yenilendi!")

    def refresh_templates(self):
        """Şablonları yeniden yükle"""
        # Ağacı temizle
        for item in self.template_tree.get_children():
            self.template_tree.delete(item)
        # Combobox'ı temizle
        self.template_combo.set('')
        # Verileri yeniden yükle
        self.load_templates()

    def refresh_groups(self):
        """Grupları yeniden yükle"""
        # Ağaçları temizle
        for item in self.group_tree.get_children():
            self.group_tree.delete(item)
        for item in self.member_tree.get_children():
            self.member_tree.delete(item)
        # Combobox'ı temizle
        self.group_combo.set('')
        # Verileri yeniden yükle
        self.load_groups()

    def refresh_settings(self):
        """SMTP ayarlarını yeniden yükle"""
        # Ağacı temizle
        for item in self.settings_tree.get_children():
            self.settings_tree.delete(item)
        # Combobox'ı temizle
        self.smtp_combo.set('')
        # Verileri yeniden yükle
        self.load_smtp_settings()

    def bulk_add_members(self):
        selected = self.group_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen bir grup seçin!")
            return
            
        # E-postaları al ve temizle
        emails_text = self.bulk_emails.get("1.0", tk.END).strip()
        if not emails_text:
            messagebox.showwarning("Uyarı", "Lütfen e-posta adresleri girin!")
            return
            
        # E-postaları satır satır ayır ve temizle
        emails = [email.strip() for email in emails_text.split('\n') if email.strip()]
        
        # E-posta formatını kontrol et
        invalid_emails = []
        valid_emails = []
        for email in emails:
            if '@' in email and '.' in email:
                valid_emails.append(email)
            else:
                invalid_emails.append(email)
        
        if invalid_emails:
            if not messagebox.askyesno("Uyarı", 
                f"Geçersiz e-postalar bulundu:\n{', '.join(invalid_emails)}\n\n"
                f"Geçerli e-postaları ({len(valid_emails)}) eklemek istiyor musunuz?"):
                return
        
        if not valid_emails:
            messagebox.showwarning("Uyarı", "Geçerli e-posta adresi bulunamadı!")
            return
            
        # Grup ID'sini al
        group_name = self.group_tree.item(selected[0])['values'][0]
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        c.execute("SELECT id FROM mail_groups WHERE name=?", (group_name,))
        group_id = c.fetchone()[0]
        
        # Mevcut e-postaları kontrol et
        c.execute("SELECT email FROM group_members WHERE group_id=?", (group_id,))
        existing_emails = {row[0] for row in c.fetchall()}
        
        # Yeni e-postaları ekle
        added_count = 0
        skipped_count = 0
        for email in valid_emails:
            if email in existing_emails:
                skipped_count += 1
                continue
                
            c.execute("""INSERT INTO group_members (group_id, email) 
                        VALUES (?, ?)""", (group_id, email))
            added_count += 1
        
        conn.commit()
        conn.close()
        
        # Sonuç mesajı
        message = f"{added_count} e-posta eklendi."
        if skipped_count > 0:
            message += f"\n{skipped_count} e-posta zaten grupta mevcut olduğu için atlandı."
        
        # Listeyi yenile
        self.group_selected(None)
        
        # Metin kutusunu temizle
        self.bulk_emails.delete("1.0", tk.END)
        
        messagebox.showinfo("Başarılı", message)

    def paste_and_clean(self):
        """Panodan yapıştır ve e-postaları temizle"""
        try:
            # Panodan metni al
            text = self.root.clipboard_get()
            
            # E-postaları ayır ve temizle
            emails = []
            for line in text.split('\n'):
                # Virgülle ayrılmış değerler varsa onları da ayır
                parts = line.replace(';', ',').split(',')
                for part in parts:
                    # E-posta benzeri metinleri bul
                    part = part.strip()
                    if '@' in part and '.' in part:
                        # Sadece e-posta kısmını al (örn: "Ad Soyad <email@domain.com>" -> "email@domain.com")
                        if '<' in part and '>' in part:
                            part = part[part.find('<')+1:part.find('>')]
                        emails.append(part.strip())
            
            # Metin kutusunu temizle ve e-postaları ekle
            self.bulk_emails.delete("1.0", tk.END)
            self.bulk_emails.insert("1.0", '\n'.join(emails))
            
        except Exception as e:
            messagebox.showerror("Hata", "Pano içeriği alınamadı!")

    def delete_members(self):
        """Seçili üyeleri sil"""
        selected = self.member_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Lütfen silinecek üyeleri seçin!")
            return
            
        if not messagebox.askyesno("Onay", 
            f"Seçili {len(selected)} üyeyi silmek istediğinizden emin misiniz?"):
            return
            
        # Grup ID'sini al
        group_selected = self.group_tree.selection()
        if not group_selected:
            return
        
        group_name = self.group_tree.item(group_selected[0])['values'][0]
        
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        
        try:
            # Grup ID'sini al
            c.execute("SELECT id FROM mail_groups WHERE name=?", (group_name,))
            group_id = c.fetchone()[0]
            
            # Seçili üyelerin e-postalarını al
            emails = [self.member_tree.item(item)['values'][0] for item in selected]
            
            # Üyeleri sil
            c.execute("""DELETE FROM group_members 
                        WHERE group_id=? AND email IN ({})""".format(
                        ','.join(['?']*len(emails))), 
                        [group_id] + emails)
            
            conn.commit()
            
            # Listeden kaldır
            for item in selected:
                self.member_tree.delete(item)
                
            messagebox.showinfo("Başarılı", f"{len(selected)} üye silindi!")
            
        except Exception as e:
            messagebox.showerror("Hata", f"Silme işlemi sırasında hata oluştu: {str(e)}")
        finally:
            conn.close()

    def delete_all_members(self):
        """Gruptaki tüm üyeleri sil"""
        group_selected = self.group_tree.selection()
        if not group_selected:
            messagebox.showwarning("Uyarı", "Lütfen bir grup seçin!")
            return
            
        group_name = self.group_tree.item(group_selected[0])['values'][0]
        
        if not messagebox.askyesno("Onay", 
            f"{group_name} grubundaki TÜM üyeleri silmek istediğinizden emin misiniz?"):
            return
            
        conn = sqlite3.connect('mail_sender.db')
        c = conn.cursor()
        
        try:
            # Grup ID'sini al
            c.execute("SELECT id FROM mail_groups WHERE name=?", (group_name,))
            group_id = c.fetchone()[0]
            
            # Üye sayısını al
            c.execute("SELECT COUNT(*) FROM group_members WHERE group_id=?", (group_id,))
            member_count = c.fetchone()[0]
            
            # Tüm üyeleri sil
            c.execute("DELETE FROM group_members WHERE group_id=?", (group_id,))
            conn.commit()
            
            # Listeyi temizle
            for item in self.member_tree.get_children():
                self.member_tree.delete(item)
                
            messagebox.showinfo("Başarılı", f"{member_count} üye silindi!")
            
        except Exception as e:
            messagebox.showerror("Hata", f"Silme işlemi sırasında hata oluştu: {str(e)}")
        finally:
            conn.close()

    def load_logs(self, where_clause=""):
        """Log kayıtlarını yükle"""
        try:
            # Ağacı temizle
            for item in self.log_tree.get_children():
                self.log_tree.delete(item)
                
            conn = sqlite3.connect('mail_sender.db')
            c = conn.cursor()
            
            # Önce tablo var mı kontrol et
            c.execute("""SELECT name FROM sqlite_master 
                        WHERE type='table' AND name='mail_logs'""")
            if not c.fetchone():
                return
            
            query = """SELECT send_date, smtp_profile, group_name, template_name,
                             recipient_count, success_count, failed_count, status
                      FROM mail_logs"""
                      
            if where_clause:
                query += f" WHERE {where_clause}"
                
            query += " ORDER BY send_date DESC"
            
            c.execute(query)
            logs = c.fetchall()
            
            for log in logs:
                self.log_tree.insert('', 'end', values=log)
                
        except Exception as e:
            print(f"Log yükleme hatası: {str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def filter_logs(self):
        """Logları filtreleme"""
        conditions = []
        
        # Tarih filtresi
        if self.start_date.get():
            conditions.append(f"send_date >= '{self.start_date.get()}'")
        if self.end_date.get():
            conditions.append(f"send_date <= '{self.end_date.get()}'")
            
        # SMTP profili filtresi
        if self.filter_smtp.get():
            conditions.append(f"smtp_profile = '{self.filter_smtp.get()}'")
            
        # Grup filtresi
        if self.filter_group.get():
            conditions.append(f"group_name = '{self.filter_group.get()}'")
            
        where_clause = " AND ".join(conditions)
        self.load_logs(where_clause)

    def clear_filters(self):
        """Filtreleri temizle"""
        self.start_date.delete(0, tk.END)
        self.end_date.delete(0, tk.END)
        self.filter_smtp.set('')
        self.filter_group.set('')
        self.load_logs()

    def export_logs(self):
        """Logları Excel'e aktar"""
        try:
            import pandas as pd
            from tkinter import filedialog
            
            # Dosya adı al
            filename = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                title="Raporu Kaydet"
            )
            
            if not filename:
                return
                
            # Verileri al
            data = []
            columns = ['Tarih/Saat', 'SMTP Profili', 'Grup', 'Şablon', 
                      'Alıcı Sayısı', 'Başarılı', 'Başarısız', 'Durum']
                      
            for item in self.log_tree.get_children():
                data.append(self.log_tree.item(item)['values'])
                
            # DataFrame oluştur ve kaydet
            df = pd.DataFrame(data, columns=columns)
            df.to_excel(filename, index=False)
            
            messagebox.showinfo("Başarılı", "Rapor başarıyla kaydedildi!")
            
        except Exception as e:
            messagebox.showerror("Hata", f"Dışa aktarma sırasında hata oluştu: {str(e)}")

    def on_settings_select(self, event):
        selected = self.settings_tree.selection()
        if not selected:
            return

        # Seçilen kaydın bilgilerini al
        item = self.settings_tree.item(selected[0])
        values = item['values']

        # Form alanlarını doldur
        self.setting_entries['Profil Adı:'].delete(0, tk.END)
        self.setting_entries['Profil Adı:'].insert(0, values[0])

        self.setting_entries['SMTP Sunucu:'].delete(0, tk.END)
        self.setting_entries['SMTP Sunucu:'].insert(0, values[1])

        self.setting_entries['SMTP Port:'].delete(0, tk.END)
        self.setting_entries['SMTP Port:'].insert(0, values[2])

        self.setting_entries['IMAP Sunucu:'].delete(0, tk.END)
        self.setting_entries['IMAP Sunucu:'].insert(0, values[3])

        self.setting_entries['IMAP Port:'].delete(0, tk.END)
        self.setting_entries['IMAP Port:'].insert(0, values[4])

        self.setting_entries['E-posta:'].delete(0, tk.END)
        self.setting_entries['E-posta:'].insert(0, values[5])

        self.setting_entries['Gönderici Adı:'].delete(0, tk.END)
        self.setting_entries['Gönderici Adı:'].insert(0, values[6])

        self.setting_entries['Batch Boyutu:'].delete(0, tk.END)
        self.setting_entries['Batch Boyutu:'].insert(0, values[7])

        self.setting_entries['Bekleme Süresi (sn):'].delete(0, tk.END)
        self.setting_entries['Bekleme Süresi (sn):'].insert(0, values[8])

        # Şifreyi de doldur (ama sadece entry'de göster, tabloda yok)
        profile_name = values[0]
        if hasattr(self, '_smtp_passwords') and profile_name in self._smtp_passwords:
            self.setting_entries['Şifre:'].delete(0, tk.END)
            self.setting_entries['Şifre:'].insert(0, self._smtp_passwords[profile_name])

if __name__ == "__main__":
    root = tk.Tk()
    app = MailGondericiApp(root)
    root.mainloop() 