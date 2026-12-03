import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import threading
import queue
import shutil
import re
import os
import sys


def find_tool(name):
    if getattr(sys, "frozen", False):
        for filename in (name + ".exe", name):
            path = os.path.join(sys._MEIPASS, filename)
            if os.path.isfile(path):
                return path

    return shutil.which(name) or shutil.which(name + ".exe")


if getattr(sys, "frozen", False):
    os.environ["PATH"] = sys._MEIPASS + os.pathsep + os.environ.get("PATH", "")


class Downloader:

    def __init__(self, root):

        self.root = root
        self.root.title("YouTube Downloader")
        self.root.geometry("800x700")
        self.root.minsize(680, 600)
        self.root.configure(bg="#202633")

        self.folder = os.path.join(
            os.path.expanduser("~"), "Vidéos"
        )

        os.makedirs(self.folder, exist_ok=True)

        self.events = queue.Queue()
        self.items = []
        self.running = False

        self.build_interface()

        self.root.after(150, self.check_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    # -------------------------------------------------
    # INTERFACE
    # -------------------------------------------------

    def build_interface(self):

        bg = "#202633"
        panel = "#2c3545"
        white = "#ffffff"

        tk.Label(
            self.root,
            text="▶ YOUTUBE DOWNLOADER",
            font=("Arial", 22, "bold"),
            bg=bg,
            fg=white
        ).pack(pady=(18, 3))

        tk.Label(
            self.root,
            text="Gestionnaire de téléchargements Ubuntu",
            bg=bg,
            fg="#bdc8d8"
        ).pack(pady=(0, 15))

        box = tk.Frame(
            self.root,
            bg=panel,
            padx=15,
            pady=12
        )

        box.pack(fill="x", padx=20)

        tk.Label(
            box,
            text="COLLE TES LIENS YOUTUBE (un par ligne)",
            bg=panel,
            fg=white,
            font=("Arial", 10, "bold")
        ).pack(anchor="w")

        self.links = tk.Text(
            box,
            height=4,
            font=("Arial", 11),
            bg="#f1f3f6",
            fg="#202633",
            wrap="word"
        )

        self.links.pack(fill="x", pady=8)

        self.links.bind(
            "<Button-3>",
            self.show_context_menu
        )

        self.context_menu = tk.Menu(
            self.root,
            tearoff=0
        )

        for label, event in [
            ("Couper", "<<Cut>>"),
            ("Copier", "<<Copy>>"),
            ("Coller", "<<Paste>>")
        ]:

            self.context_menu.add_command(
                label=label,
                command=lambda e=event:
                self.links.event_generate(e)
            )

        self.context_menu.add_separator()

        self.context_menu.add_command(
            label="Tout sélectionner",
            command=lambda:
            self.links.tag_add("sel", "1.0", "end-1c")
        )

        tk.Button(
            box,
            text="+ AJOUTER À LA LISTE",
            command=self.add_links,
            bg="#3478c8",
            fg=white,
            relief="flat",
            cursor="hand2"
        ).pack(anchor="e", ipady=5, ipadx=10)

        # OPTIONS

        options = tk.Frame(
            self.root,
            bg=bg
        )

        options.pack(
            fill="x",
            padx=20,
            pady=12
        )

        self.format = tk.StringVar(value="MP4")
        self.quality = tk.StringVar(value="1080p")

        tk.Label(
            options,
            text="Format :",
            bg=bg,
            fg=white
        ).pack(side="left")

        ttk.Combobox(
            options,
            textvariable=self.format,
            values=["MP4", "MP3"],
            state="readonly",
            width=9
        ).pack(side="left", padx=8)

        tk.Label(
            options,
            text="Qualité :",
            bg=bg,
            fg=white
        ).pack(side="left", padx=(15, 0))

        ttk.Combobox(
            options,
            textvariable=self.quality,
            values=[
                "Meilleure qualité",
                "1080p",
                "720p",
                "480p"
            ],
            state="readonly",
            width=19
        ).pack(side="left", padx=8)

        # DESTINATION

        folder_frame = tk.Frame(
            self.root,
            bg=bg
        )

        folder_frame.pack(
            fill="x",
            padx=20,
            pady=5
        )

        tk.Label(
            folder_frame,
            text="Destination :",
            bg=bg,
            fg=white
        ).pack(side="left")

        self.folder_label = tk.Label(
            folder_frame,
            text=self.folder,
            bg=bg,
            fg="#bdc8d8"
        )

        self.folder_label.pack(
            side="left",
            padx=8
        )

        tk.Button(
            folder_frame,
            text="Choisir",
            command=self.choose_folder
        ).pack(side="right")

        # TABLEAU

        tk.Label(
            self.root,
            text="LISTE DES TÉLÉCHARGEMENTS",
            bg=bg,
            fg=white,
            font=("Arial", 11, "bold")
        ).pack(
            anchor="w",
            padx=20,
            pady=(15, 5)
        )

        table_frame = tk.Frame(self.root)

        table_frame.pack(
            fill="both",
            expand=True,
            padx=20
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=("url", "status"),
            show="headings",
            height=10
        )

        self.tree.heading(
            "url",
            text="Lien vidéo"
        )

        self.tree.heading(
            "status",
            text="État"
        )

        self.tree.column(
            "url",
            width=510
        )

        self.tree.column(
            "status",
            width=130,
            anchor="center"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        # BOUTONS

        buttons = tk.Frame(
            self.root,
            bg=bg
        )

        buttons.pack(
            fill="x",
            padx=20,
            pady=10
        )

        tk.Button(
            buttons,
            text="Retirer le lien",
            command=self.remove_item
        ).pack(side="left")

        tk.Button(
            buttons,
            text="Vider la liste",
            command=self.clear_list
        ).pack(
            side="left",
            padx=8
        )

        # TELECHARGEMENT

        self.start_button = tk.Button(
            self.root,
            text="⬇  TÉLÉCHARGER TOUTE LA LISTE",
            font=("Arial", 13, "bold"),
            bg="#e84141",
            fg=white,
            relief="flat",
            cursor="hand2",
            command=self.start_download
        )

        self.start_button.pack(
            fill="x",
            padx=20,
            pady=8,
            ipady=12
        )

        self.progress = ttk.Progressbar(
            self.root,
            maximum=100,
            mode="determinate"
        )

        self.progress.pack(
            fill="x",
            padx=20,
            pady=5
        )

        self.status = tk.Label(
            self.root,
            text="En attente de liens YouTube...",
            bg=bg,
            fg="#bdc8d8",
            wraplength=750
        )

        self.status.pack(
            pady=(5, 12)
        )

    # -------------------------------------------------
    # MENU CONTEXTUEL
    # -------------------------------------------------

    def show_context_menu(self, event):

        self.context_menu.tk_popup(
            event.x_root,
            event.y_root
        )

    # -------------------------------------------------
    # AJOUT DES LIENS
    # -------------------------------------------------

    def add_links(self):

        if self.running:
            return

        text = self.links.get(
            "1.0",
            "end"
        ).strip()

        added = 0

        for url in text.splitlines():

            url = url.strip()

            if not url.startswith(
                ("https://", "http://")
            ):
                continue

            if not re.match(
                r"^https?://",
                url
            ):
                continue

            if any(
                item["url"] == url
                for item in self.items
            ):
                continue

            index = len(self.items)

            self.items.append({
                "url": url,
                "status": "En attente"
            })

            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(url, "En attente")
            )

            added += 1

        self.links.delete(
            "1.0",
            "end"
        )

        self.status.config(
            text=f"{added} lien(s) ajouté(s)."
        )

    # -------------------------------------------------
    # DOSSIER
    # -------------------------------------------------

    def choose_folder(self):

        if self.running:
            return

        folder = filedialog.askdirectory(
            initialdir=self.folder
        )

        if folder:

            self.folder = folder

            self.folder_label.config(
                text=folder
            )

    # -------------------------------------------------
    # SUPPRESSION
    # -------------------------------------------------

    def remove_item(self):

        if self.running:
            return

        for iid in self.tree.selection():

            index = int(iid)

            self.items[index] = None

            self.tree.delete(iid)

    def clear_list(self):

        if self.running:
            return

        self.items.clear()

        for iid in self.tree.get_children():

            self.tree.delete(iid)

        self.progress["value"] = 0

        self.status.config(
            text="Liste vidée."
        )

    # -------------------------------------------------
    # MISE A JOUR
    # -------------------------------------------------

    def update_item(self, index, status):

        if index < len(self.items):

            item = self.items[index]

            if item is not None:

                item["status"] = status

                iid = str(index)

                if self.tree.exists(iid):

                    self.tree.set(
                        iid,
                        "status",
                        status
                    )

    # -------------------------------------------------
    # DEMARRAGE
    # -------------------------------------------------

    def start_download(self):

        if self.running:
            return

        self.ytdlp_path = find_tool("yt-dlp")

        if not self.ytdlp_path:
            messagebox.showerror("Erreur", "yt-dlp est introuvable.")
            return

        if not find_tool("ffmpeg"):
            messagebox.showerror("Erreur", "FFmpeg est introuvable.")
            return

        pending = [
            (i, item["url"])
            for i, item in enumerate(self.items)
            if item and item["status"] in (
                "En attente",
                "Erreur"
            )
        ]

        if not pending:

            messagebox.showinfo(
                "Information",
                "Ajoute d'abord des liens."
            )

            return

        os.makedirs(
            self.folder,
            exist_ok=True
        )

        # Lecture des variables dans le thread principal

        format_choice = self.format.get()
        quality_choice = self.quality.get()
        folder_choice = self.folder

        self.running = True

        self.start_button.config(
            state="disabled"
        )

        self.progress["value"] = 0

        self.status.config(
            text="Préparation des téléchargements..."
        )

        threading.Thread(
            target=self.download_worker,
            args=(
                pending,
                format_choice,
                quality_choice,
                folder_choice
            ),
            daemon=True
        ).start()

    # -------------------------------------------------
    # TELECHARGEMENT
    # -------------------------------------------------

    def download_worker(
        self,
        pending,
        format_choice,
        quality_choice,
        folder_choice
    ):

        total = len(pending)

        success = 0
        errors = 0

        for number, (index, url) in enumerate(
            pending,
            1
        ):

            self.events.put((
                "item",
                index,
                "En cours"
            ))

            self.events.put((
                "status",
                0,
                f"Téléchargement {number}/{total}"
            ))

            cmd = [
                self.ytdlp_path,
                "--newline",
                "--no-playlist",
                "--ignore-errors",
                "-P",
                folder_choice,
                "-o",
                "%(title).150B.%(ext)s"
            ]

            if format_choice == "MP3":

                cmd += [
                    "-x",
                    "--audio-format",
                    "mp3",
                    "--audio-quality",
                    "0"
                ]

            else:

                heights = {
                    "1080p": "1080",
                    "720p": "720",
                    "480p": "480"
                }

                height = heights.get(
                    quality_choice
                )

                if height:

                    selector = (
                        f"bv*[height<={height}]+ba/"
                        f"b[height<={height}]"
                    )

                else:

                    selector = "bv*+ba/b"

                cmd += [
                    "-f",
                    selector,
                    "--merge-output-format",
                    "mp4"
                ]

            cmd.append(url)

            output_lines = []

            try:

                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1
                )

                for line in process.stdout:

                    line = line.rstrip()

                    output_lines.append(line)

                    if len(output_lines) > 30:
                        output_lines.pop(0)

                    match = re.search(
                        r"(\d+(?:\.\d+)?)%",
                        line
                    )

                    if match:

                        percentage = float(
                            match.group(1)
                        )

                        self.events.put((
                            "progress",
                            index,
                            percentage
                        ))

                code = process.wait()

                if code == 0:

                    success += 1

                    self.events.put((
                        "item",
                        index,
                        "Terminé"
                    ))

                else:

                    errors += 1

                    self.events.put((
                        "item",
                        index,
                        "Erreur"
                    ))

                    self.events.put((
                        "error",
                        index,
                        "\n".join(output_lines[-8:])
                    ))

            except Exception as error:

                errors += 1

                self.events.put((
                    "item",
                    index,
                    "Erreur"
                ))

                self.events.put((
                    "error",
                    index,
                    str(error)
                ))

            completed = number / total * 100

            self.events.put((
                "global_progress",
                0,
                completed
            ))

        self.events.put((
            "finished",
            success,
            errors
        ))

    # -------------------------------------------------
    # EVENEMENTS
    # -------------------------------------------------

    def check_events(self):

        try:

            while True:

                event = self.events.get_nowait()

                if event[0] == "item":

                    self.update_item(
                        event[1],
                        event[2]
                    )

                elif event[0] == "status":

                    self.status.config(
                        text=event[2]
                    )

                elif event[0] == "progress":

                    percentage = event[2]

                    self.status.config(
                        text=f"Téléchargement : {percentage:.1f}%"
                    )

                elif event[0] == "global_progress":

                    self.progress["value"] = event[2]

                elif event[0] == "error":

                    self.status.config(
                        text=f"Erreur sur le lien {event[1]}. Voir les détails."
                    )

                    print(
                        "\nERREUR YT-DLP :\n",
                        event[2]
                    )

                elif event[0] == "finished":

                    success = event[1]
                    errors = event[2]

                    self.running = False

                    self.start_button.config(
                        state="normal"
                    )

                    self.progress["value"] = 100

                    self.status.config(
                        text=(
                            f"Terminé : {success} réussi(s), "
                            f"{errors} erreur(s)."
                        )
                    )

                    messagebox.showinfo(
                        "Téléchargements terminés",
                        f"Réussis : {success}\n"
                        f"Erreurs : {errors}\n\n"
                        f"Dossier : {self.folder}"
                    )

        except queue.Empty:

            pass

        self.root.after(
            150,
            self.check_events
        )

    # -------------------------------------------------
    # FERMETURE
    # -------------------------------------------------

    def close(self):

        if self.running:

            if not messagebox.askyesno(
                "Fermeture",
                "Un téléchargement est en cours. "
                "Veux-tu vraiment quitter ?"
            ):
                return

        self.root.destroy()


# -------------------------------------------------
# PROGRAMME PRINCIPAL
# -------------------------------------------------

if __name__ == "__main__":

    root = tk.Tk()

    app = Downloader(root)

    root.mainloop()

