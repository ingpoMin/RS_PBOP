import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from abc import ABC, abstractmethod
import random
from datetime import date
import re

def init_db():
    conn = sqlite3.connect('rumahsakit.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS pasien
                 (id_pasien TEXT PRIMARY KEY, nama TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS pendaftaran
                 (no_reg TEXT PRIMARY KEY, id_pasien TEXT, tanggal TEXT, status TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS pemeriksaan_fisik
                 (no_reg TEXT PRIMARY KEY, tb REAL, bb REAL, suhu REAL, tensi TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS rekam_medis
                 (no_reg TEXT PRIMARY KEY, diagnosa TEXT, resep TEXT)''')
                 
    c.execute('''CREATE TABLE IF NOT EXISTS tagihan
                 (no_reg TEXT PRIMARY KEY, total INTEGER, status_bayar TEXT)''')

    conn.commit()
    conn.close()

class Manusia(ABC):
    def __init__(self, nama, id_identitas):
        self.__nama = nama
        self.__id_identitas = id_identitas

    @property
    def nama(self):
        return self.__nama

    @property
    def id_identitas(self):
        return self.__id_identitas

    @abstractmethod
    def get_peran(self):
        pass

class Pasien(Manusia):
    def __init__(self, nama, id_pasien):
        super().__init__(nama, id_pasien)
    
    def get_peran(self):
        return "Pasien"

class Staff(Manusia):
    def __init__(self, nama, id_staff):
        super().__init__(nama, id_staff)

class StaffFrontDesk(Staff):
    def get_peran(self):
        return "Front Desk"
    
    def buat_pendaftaran(self, pasien):
        conn = sqlite3.connect('rumahsakit.db')
        c = conn.cursor()
        no_reg = f"REG-{random.randint(1000,9999)}"
        tanggal = date.today().strftime("%Y-%m-%d")
        
        try:
            c.execute("INSERT OR IGNORE INTO pasien VALUES (?, ?)", (pasien.id_identitas, pasien.nama))
            c.execute("INSERT INTO pendaftaran VALUES (?, ?, ?, ?)", (no_reg, pasien.id_identitas, tanggal, 'Antri'))
            conn.commit()
            conn.close()
            return no_reg
        except Exception as e:
            return None

class TenagaMedis(Staff):
    def get_peran(self):
        return "Perawat/Tenaga Medis"

    def input_data_fisik(self, no_reg, tb, bb, suhu, tensi):
        conn = sqlite3.connect('rumahsakit.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO pemeriksaan_fisik VALUES (?, ?, ?, ?, ?)", (no_reg, tb, bb, suhu, tensi))
            c.execute("UPDATE pendaftaran SET status = 'Diperiksa Perawat' WHERE no_reg = ?", (no_reg,))
            conn.commit()
            return True
        except:
            return False
        finally:
            conn.close()

class Dokter(Staff):
    def get_peran(self):
        return "Dokter Spesialis"

    def input_diagnosa(self, no_reg, diagnosa, resep):
        conn = sqlite3.connect('rumahsakit.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO rekam_medis VALUES (?, ?, ?)", (no_reg, diagnosa, resep))
            c.execute("UPDATE pendaftaran SET status = 'Selesai Dokter' WHERE no_reg = ?", (no_reg,))
            
            biaya = random.randint(50000, 200000)
            c.execute("INSERT INTO tagihan VALUES (?, ?, ?)", (no_reg, biaya, 'Belum Lunas'))
            
            conn.commit()
            return True
        except:
            return False
        finally:
            conn.close()

class Kasir(Staff):
    def get_peran(self):
        return "Kasir"

    def proses_bayar(self, no_reg):
        conn = sqlite3.connect('rumahsakit.db')
        c = conn.cursor()
        try:
            c.execute("UPDATE tagihan SET status_bayar = 'Lunas' WHERE no_reg = ?", (no_reg,))
            c.execute("UPDATE pendaftaran SET status = 'Selesai' WHERE no_reg = ?", (no_reg,))
            conn.commit()
            return True
        except:
            return False
        finally:
            conn.close()

class RumahSakitApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistem Informasi Rumah Sakit Terpadu")
        self.root.geometry("800x600")
        init_db()

        tabControl = ttk.Notebook(root)
        
        self.tab1 = ttk.Frame(tabControl)
        self.tab2 = ttk.Frame(tabControl)
        self.tab3 = ttk.Frame(tabControl)
        self.tab4 = ttk.Frame(tabControl)
        
        tabControl.add(self.tab1, text='1. Pendaftaran (Front Desk)')
        tabControl.add(self.tab2, text='2. Pemeriksaan Awal (Perawat)')
        tabControl.add(self.tab3, text='3. Diagnosa (Dokter)')
        tabControl.add(self.tab4, text='4. Pembayaran (Kasir)')
        tabControl.pack(expand=1, fill="both")
        
        self.setup_front_desk()
        self.setup_perawat()
        self.setup_dokter()
        self.setup_kasir()

    def refresh_combos(self):
        conn = sqlite3.connect('rumahsakit.db')
        c = conn.cursor()
        
        c.execute("SELECT no_reg FROM pendaftaran WHERE status='Antri'")
        antri = [row[0] for row in c.fetchall()]
        self.combo_reg_perawat['values'] = antri
        
        c.execute("SELECT no_reg FROM pendaftaran WHERE status='Diperiksa Perawat'")
        siap_dokter = [row[0] for row in c.fetchall()]
        self.combo_reg_dokter['values'] = siap_dokter

        c.execute("SELECT t.no_reg FROM tagihan t JOIN pendaftaran p ON t.no_reg = p.no_reg WHERE t.status_bayar='Belum Lunas'")
        siap_bayar = [row[0] for row in c.fetchall()]
        self.combo_reg_kasir['values'] = siap_bayar
        
        conn.close()

    def setup_front_desk(self):
        lbl = tk.Label(self.tab1, text="Form Pendaftaran Pasien", font=("Arial", 14, "bold"))
        lbl.pack(pady=10)
        
        frame = tk.Frame(self.tab1)
        frame.pack(pady=10)
        
        tk.Label(frame, text="Nama Pasien:").grid(row=0, column=0, padx=5, pady=5)
        self.entry_nama = tk.Entry(frame)
        self.entry_nama.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="ID Pasien (NIK):").grid(row=1, column=0, padx=5, pady=5)
        self.entry_id = tk.Entry(frame)
        self.entry_id.grid(row=1, column=1, padx=5, pady=5)
        
        btn = tk.Button(self.tab1, text="Daftarkan Pasien", command=self.action_daftar)
        btn.pack(pady=10)
        
        self.lbl_hasil_daftar = tk.Label(self.tab1, text="", fg="green")
        self.lbl_hasil_daftar.pack()

    def action_daftar(self):
        nama = self.entry_nama.get().strip()
        id_pasien = self.entry_id.get().strip()
        
        if not nama or not id_pasien:
            messagebox.showwarning("Warning", "Nama dan ID tidak boleh kosong!")
            return

        if not re.match(r"^[a-zA-Z\s]+$", nama):
            messagebox.showerror("Error Logika", "Nama harus berupa huruf, tidak boleh ada angka atau simbol!")
            return

        if not id_pasien.isdigit():
            messagebox.showerror("Error Logika", "ID Pasien/NIK harus berupa angka!")
            return

        pasien = Pasien(nama, id_pasien)
        fd = StaffFrontDesk("Admin", "S001")
        no_reg = fd.buat_pendaftaran(pasien)
        
        if no_reg:
            self.lbl_hasil_daftar.config(text=f"Sukses! No Reg: {no_reg}")
            self.refresh_combos()
            self.entry_nama.delete(0, tk.END)
            self.entry_id.delete(0, tk.END)
        else:
            messagebox.showerror("Error", "Gagal mendaftar. Kemungkinan ID duplikat.")

    def setup_perawat(self):
        lbl = tk.Label(self.tab2, text="Pemeriksaan Fisik Awal", font=("Arial", 14, "bold"))
        lbl.pack(pady=10)
        
        frame = tk.Frame(self.tab2)
        frame.pack(pady=10)
        
        tk.Label(frame, text="Pilih No Registrasi:").grid(row=0, column=0, padx=5, pady=5)
        self.combo_reg_perawat = ttk.Combobox(frame)
        self.combo_reg_perawat.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Tinggi Badan (cm):").grid(row=1, column=0, padx=5, pady=5)
        self.entry_tb = tk.Entry(frame)
        self.entry_tb.grid(row=1, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Berat Badan (kg):").grid(row=2, column=0, padx=5, pady=5)
        self.entry_bb = tk.Entry(frame)
        self.entry_bb.grid(row=2, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Suhu Tubuh (C):").grid(row=3, column=0, padx=5, pady=5)
        self.entry_suhu = tk.Entry(frame)
        self.entry_suhu.grid(row=3, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Tensi Darah (cth: 120/80):").grid(row=4, column=0, padx=5, pady=5)
        self.entry_tensi = tk.Entry(frame)
        self.entry_tensi.grid(row=4, column=1, padx=5, pady=5)
        
        btn = tk.Button(self.tab2, text="Simpan Data Fisik", command=self.action_perawat)
        btn.pack(pady=10)

    def action_perawat(self):
        no_reg = self.combo_reg_perawat.get()
        if not no_reg:
            messagebox.showwarning("Warning", "Pilih No Registrasi dulu!")
            return

        try:
            tb = float(self.entry_tb.get())
            bb = float(self.entry_bb.get())
            suhu = float(self.entry_suhu.get())
            tensi = self.entry_tensi.get().strip()

            if tb <= 0 or bb <= 0:
                messagebox.showerror("Error Logika", "Tinggi dan Berat badan harus lebih dari 0!")
                return
            
            if not (30 <= suhu <= 45):
                 messagebox.showerror("Error Logika", "Suhu tubuh tidak masuk akal untuk manusia!")
                 return

            if not re.match(r"^\d+/\d+$", tensi):
                messagebox.showerror("Error Logika", "Format Tensi salah! Gunakan format '120/80'")
                return

            perawat = TenagaMedis("Suster Siti", "P001")
            sukses = perawat.input_data_fisik(no_reg, tb, bb, suhu, tensi)
            
            if sukses:
                messagebox.showinfo("Sukses", "Data fisik tersimpan!")
                self.refresh_combos()
                self.combo_reg_perawat.set('')
                self.entry_tb.delete(0, tk.END)
                self.entry_bb.delete(0, tk.END)
                self.entry_suhu.delete(0, tk.END)
                self.entry_tensi.delete(0, tk.END)
            else:
                messagebox.showerror("Error", "Gagal menyimpan.")

        except ValueError:
            messagebox.showerror("Error Input", "TB, BB, dan Suhu harus berupa angka!")

    def setup_dokter(self):
        lbl = tk.Label(self.tab3, text="Pemeriksaan Dokter & Diagnosa", font=("Arial", 14, "bold"))
        lbl.pack(pady=10)
        
        frame = tk.Frame(self.tab3)
        frame.pack(pady=10)
        
        tk.Label(frame, text="Pilih Pasien (Siap Periksa):").grid(row=0, column=0, padx=5, pady=5)
        self.combo_reg_dokter = ttk.Combobox(frame)
        self.combo_reg_dokter.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Diagnosa:").grid(row=1, column=0, padx=5, pady=5)
        self.entry_diagnosa = tk.Text(frame, height=3, width=30)
        self.entry_diagnosa.grid(row=1, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Resep Obat:").grid(row=2, column=0, padx=5, pady=5)
        self.entry_resep = tk.Text(frame, height=3, width=30)
        self.entry_resep.grid(row=2, column=1, padx=5, pady=5)
        
        btn = tk.Button(self.tab3, text="Simpan Diagnosa & Resep", command=self.action_dokter)
        btn.pack(pady=10)

    def action_dokter(self):
        no_reg = self.combo_reg_dokter.get()
        diagnosa = self.entry_diagnosa.get("1.0", tk.END).strip()
        resep = self.entry_resep.get("1.0", tk.END).strip()

        if not no_reg or not diagnosa or not resep:
             messagebox.showwarning("Warning", "Diagnosa dan Resep tidak boleh kosong!")
             return

        dokter = Dokter("Dr. Budi", "D001")
        sukses = dokter.input_diagnosa(no_reg, diagnosa, resep)
        
        if sukses:
            messagebox.showinfo("Sukses", "Diagnosa tersimpan dan Tagihan dibuat!")
            self.refresh_combos()
            self.combo_reg_dokter.set('')
            self.entry_diagnosa.delete("1.0", tk.END)
            self.entry_resep.delete("1.0", tk.END)

    def setup_kasir(self):
        lbl = tk.Label(self.tab4, text="Kasir & Pembayaran", font=("Arial", 14, "bold"))
        lbl.pack(pady=10)
        
        frame = tk.Frame(self.tab4)
        frame.pack(pady=10)
        
        tk.Label(frame, text="Pilih Tagihan:").grid(row=0, column=0, padx=5, pady=5)
        self.combo_reg_kasir = ttk.Combobox(frame)
        self.combo_reg_kasir.grid(row=0, column=1, padx=5, pady=5)
        self.combo_reg_kasir.bind("<<ComboboxSelected>>", self.cek_total_tagihan)
        
        self.lbl_total = tk.Label(frame, text="Total: Rp 0", font=("Arial", 12))
        self.lbl_total.grid(row=1, column=0, columnspan=2, pady=10)
        
        btn = tk.Button(self.tab4, text="Proses Pembayaran (Lunas)", command=self.action_kasir, bg="orange")
        btn.pack(pady=10)

    def cek_total_tagihan(self, event):
        no_reg = self.combo_reg_kasir.get()
        conn = sqlite3.connect('rumahsakit.db')
        c = conn.cursor()
        c.execute("SELECT total FROM tagihan WHERE no_reg=?", (no_reg,))
        res = c.fetchone()
        if res:
            self.lbl_total.config(text=f"Total: Rp {res[0]:,}")
        conn.close()

    def action_kasir(self):
        no_reg = self.combo_reg_kasir.get()
        if no_reg:
            kasir = Kasir("Mba Kasir", "K001")
            sukses = kasir.proses_bayar(no_reg)
            if sukses:
                messagebox.showinfo("Lunas", "Pembayaran Berhasil! Pasien boleh pulang.")
                self.refresh_combos()
                self.lbl_total.config(text="Total: Rp 0")
                self.combo_reg_kasir.set('')

if __name__ == "__main__":
    root = tk.Tk()
    app = RumahSakitApp(root)
    root.mainloop()