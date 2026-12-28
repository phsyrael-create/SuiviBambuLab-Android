import json
import os
import socket
import threading
import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex

Window.clearcolor = get_color_from_hex("#121212")

DOMAINE_API = "https:" + "//" + "api." + "bambulab." + "com/v1/"
API_LOGIN = DOMAINE_API + "user-service/user/login"
API_CODE = DOMAINE_API + "user-service/user/sendemail/code"
API_TASKS = DOMAINE_API + "user-service/my/tasks"
API_DEVICES = DOMAINE_API + "iot-service/api/user/bind"

HEADERS_BASE = {
    "User-Agent": "bambu_network_agent/01.09.05.01",
    "Content-Type": "application/json",
    "Accept": "application/json"
}

MAINT_DEFAUT = [
    {"id": "carbone", "nom": "Tiges carbone & ventilos", "seuil": 200, "dernier": 0},
    {"id": "graisse", "nom": "Axes acier & vis Z", "seuil": 500, "dernier": 0},
    {"id": "buse", "nom": "Buse, lame & tubes PTFE", "seuil": 800, "dernier": 0},
    {"id": "filtre", "nom": "Filtre charbon actif", "seuil": 1440, "dernier": 0}
]

def detecter_ip_bambu():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(2.5)
        sock.bind(("", 2021))
        data, addr = sock.recvfrom(2048)
        sock.close()
        if b"bambulab" in data.lower() or b"3dprinter" in data.lower():
            return addr[0]
    except Exception:
        pass
    return None

class SuiviBambuApp(App):
    def build(self):
        self.title = "Suivi Bambu Lab"
        self.dossier = self.user_data_dir
        os.makedirs(self.dossier, exist_ok=True)
        self.fichier_data = os.path.join(self.dossier, "compteur_p1s.json")
        self.fichier_token = os.path.join(self.dossier, "token_local.json")
        self.fichier_sync = os.path.join(self.dossier, "sync_path.txt")
        self.data = None

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

        self.lbl_titre = Label(text="BAMBU LAB", font_size="20sp", bold=True, color=get_color_from_hex("#00AE42"), size_hint_y=None, height=dp(28))
        root.add_widget(self.lbl_titre)

        self.lbl_reseau = Label(text="Recherche Wi-Fi local...", font_size="12sp", color=get_color_from_hex("#888888"), size_hint_y=None, height=dp(20))
        root.add_widget(self.lbl_reseau)

        self.lbl_heures = Label(text="-- h -- min", font_size="34sp", bold=True, color=(1, 1, 1, 1), size_hint_y=None, height=dp(44))
        root.add_widget(self.lbl_heures)

        self.lbl_dec = Label(text="0.00 heures cumulees", font_size="13sp", color=get_color_from_hex("#A0A0A0"), size_hint_y=None, height=dp(20))
        root.add_widget(self.lbl_dec)

        tabs = TabbedPanel(do_default_tab=False, tab_width=dp(160), background_color=get_color_from_hex("#1E1E1E"))
        tab_m = TabbedPanelItem(text="Maintenance")
        self.box_maint = BoxLayout(orientation="vertical", padding=dp(6), spacing=dp(6))
        tab_m.add_widget(self.box_maint)
        tabs.add_widget(tab_m)

        tab_h = TabbedPanelItem(text="10 Dernieres")
        scroll = ScrollView()
        self.box_hist = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4), padding=dp(4))
        self.box_hist.bind(minimum_height=self.box_hist.setter("height"))
        scroll.add_widget(self.box_hist)
        tab_h.add_widget(scroll)
        tabs.add_widget(tab_h)
        root.add_widget(tabs)

        self.lbl_statut = Label(text="Initialisation...", font_size="12sp", color=get_color_from_hex("#CCCCCC"), size_hint_y=None, height=dp(28))
        root.add_widget(self.lbl_statut)

        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        self.btn_act = Button(text="Actualiser", background_normal="", background_color=get_color_from_hex("#00AE42"), bold=True)
        self.btn_act.bind(on_release=lambda x: self.lancer_synchro())
        btn_cor = Button(text="Corriger", background_normal="", background_color=get_color_from_hex("#333333"))
        btn_cor.bind(on_release=lambda x: self.popup_correction())
        btn_dir = Button(text="Dossier Sync", background_normal="", background_color=get_color_from_hex("#0078D4"))
        btn_dir.bind(on_release=lambda x: self.popup_dossier_sync())
        btns.add_widget(self.btn_act)
        btns.add_widget(btn_cor)
        btns.add_widget(btn_dir)
        root.add_widget(btns)

        Clock.schedule_once(lambda dt: self.lancer_synchro(), 0.3)
        return root
    def set_statut(self, txt, hex_col="#CCCCCC"):
        def maj(dt):
            self.lbl_statut.text = txt
            self.lbl_statut.color = get_color_from_hex(hex_col)
        Clock.schedule_once(maj)

    def charger_json(self, p):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def sauvegarder_json(self, p, c):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=4)

    def chemin_sync_externe(self):
        if os.path.exists(self.fichier_sync):
            with open(self.fichier_sync, "r", encoding="utf-8") as f:
                d = f.read().strip()
            if d and os.path.isdir(d):
                return os.path.join(d, "compteur_p1s.json")
        return None

    def sync_depuis_externe(self):
        ext = self.chemin_sync_externe()
        if ext and os.path.exists(ext):
            try:
                self.sauvegarder_json(self.fichier_data, self.charger_json(ext))
            except Exception:
                pass

    def sync_vers_externe(self):
        ext = self.chemin_sync_externe()
        if ext and self.data:
            try:
                self.sauvegarder_json(ext, self.data)
                return True
            except Exception:
                pass
        return False

    def rafraichir_ui(self):
        if not self.data:
            return
        th = self.data["secondes_totales"] / 3600
        if "maintenances" not in self.data:
            self.data["maintenances"] = [dict(m, dernier=round(th, 2)) for m in MAINT_DEFAUT]

        def maj(dt):
            self.lbl_heures.text = f"{int(th)} h {int((th % 1) * 60):02d} min"
            self.lbl_dec.text = f"{th:.2f} heures cumulees"
            self.box_maint.clear_widgets()
            for i, m in enumerate(self.data["maintenances"]):
                row = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(52), padding=dp(4))
                top = BoxLayout(size_hint_y=None, height=dp(26))
                ecoule = max(0.0, th - m["dernier"])
                seuil = m["seuil"]
                ratio = min(1.0, ecoule / seuil) if seuil > 0 else 1.0
                col = "#00AE42" if ratio < 0.8 else ("#FFA500" if ratio < 1.0 else "#FF4444")
                top.add_widget(Label(text=m["nom"], font_size="12sp", halign="left", valign="middle"))
                top.add_widget(Label(text=f"{int(ecoule)}/{seuil}h", font_size="12sp", color=get_color_from_hex(col), size_hint_x=None, width=dp(75)))
                btn_f = Button(text="Fait", size_hint_x=None, width=dp(52), background_normal="", background_color=get_color_from_hex("#3A3A3A"), font_size="11sp")
                btn_f.bind(on_release=lambda x, idx=i: self.valider_maint(idx))
                top.add_widget(btn_f)
                pb = ProgressBar(max=100, value=int(ratio * 100), size_hint_y=None, height=dp(8))
                row.add_widget(top)
                row.add_widget(pb)
                self.box_maint.add_widget(row)

            self.box_hist.clear_widgets()
            for p in self.data.get("historique_10", []):
                ligne = BoxLayout(size_hint_y=None, height=dp(28))
                dm = int(p.get("duree", 0) // 60)
                ligne.add_widget(Label(text=p.get("titre", "Piece")[:28], font_size="12sp"))
                ligne.add_widget(Label(text=f"{dm//60}h {dm%60:02d}m", font_size="12sp", bold=True, color=get_color_from_hex("#00AE42"), size_hint_x=None, width=dp(70)))
                self.box_hist.add_widget(ligne)
        Clock.schedule_once(maj)

    def valider_maint(self, idx):
        th = self.data["secondes_totales"] / 3600
        self.data["maintenances"][idx]["dernier"] = round(th, 2)
        self.sauvegarder_json(self.fichier_data, self.data)
        self.rafraichir_ui()
        ok = self.sync_vers_externe()
        self.set_statut(f"Entretien valide ({'Sync OK' if ok else 'Local'})", "#00AE42")
    def demander_popup(self, titre, msg, masque=False):
        res = {"val": None}
        ev = threading.Event()
        def ouvrir(dt):
            box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))
            box.add_widget(Label(text=msg, font_size="13sp"))
            ti = TextInput(multiline=False, password=masque, size_hint_y=None, height=dp(38))
            btn = Button(text="Valider", size_hint_y=None, height=dp(40), background_normal="", background_color=get_color_from_hex("#00AE42"))
            box.add_widget(ti)
            box.add_widget(btn)
            pop = Popup(title=titre, content=box, size_hint=(0.88, None), height=dp(210), auto_dismiss=False)
            def ok(x):
                res["val"] = ti.text.strip()
                pop.dismiss()
                ev.set()
            btn.bind(on_release=ok)
            pop.open()
        Clock.schedule_once(ouvrir)
        ev.wait()
        return res["val"]

    def popup_correction(self):
        if not self.data:
            return
        def tache():
            act = self.data["secondes_totales"] / 3600
            v = self.demander_popup("Corriger", f"Actuel : {act:.2f} h\nNouveau total :")
            if v:
                try:
                    nh = float(v.replace(",", "."))
                    self.data["secondes_totales"] = int(nh * 3600)
                    self.sauvegarder_json(self.fichier_data, self.data)
                    self.rafraichir_ui()
                    ok = self.sync_vers_externe()
                    self.set_statut(f"Corrige a {nh:.2f} h ({'Sync OK' if ok else 'Local'})", "#00AE42")
                except Exception:
                    self.set_statut("Valeur invalide", "#FF5555")
        threading.Thread(target=tache, daemon=True).start()

    def popup_dossier_sync(self):
        def tache():
            actuel = "/storage/emulated/0/Download/SuiviP1S"
            if os.path.exists(self.fichier_sync):
                with open(self.fichier_sync, "r", encoding="utf-8") as f:
                    actuel = f.read().strip()
            v = self.demander_popup("Dossier Sync Cloud", f"Chemin dossier synchronise :\n(ex: {actuel})")
            if v:
                os.makedirs(v, exist_ok=True)
                with open(self.fichier_sync, "w", encoding="utf-8") as f:
                    f.write(v)
                self.set_statut("Dossier enregistre !", "#00AE42")
                self.lancer_synchro()
        threading.Thread(target=tache, daemon=True).start()

    def se_connecter_bambu(self):
        td = self.charger_json(self.fichier_token)
        if td and "accessToken" in td:
            return td["accessToken"]
        email = self.demander_popup("Connexion Bambu Lab", "E-mail Bambu Lab :")
        pwd = self.demander_popup("Connexion Bambu Lab", "Mot de passe :", masque=True)
        rep = requests.post(API_LOGIN, headers=HEADERS_BASE, json={"account": email, "password": pwd, "apiError": ""}).json()
        if rep.get("loginType") == "verifyCode":
            requests.post(API_CODE, headers=HEADERS_BASE, json={"email": email, "type": "codeLogin"})
            code = self.demander_popup("Verification", "Code a 6 chiffres recu par e-mail :")
            rep = requests.post(API_LOGIN, headers=HEADERS_BASE, json={"account": email, "code": code}).json()
        token = rep.get("accessToken")
        if not token:
            raise Exception("Echec connexion Bambu Lab")
        self.sauvegarder_json(self.fichier_token, {"accessToken": token})
        return token

    def lancer_synchro(self):
        self.btn_act.disabled = True
        threading.Thread(target=self._proc, daemon=True).start()

    def _proc(self):
        try:
            ip = detecter_ip_bambu()
            Clock.schedule_once(lambda dt: setattr(self.lbl_reseau, "text", f"IP locale : {ip}" if ip else "Hors Wi-Fi imprimante"))
            self.sync_depuis_externe()
            self.data = self.charger_json(self.fichier_data)

            if self.data is None:
                v = self.demander_popup("Initialisation", "Heures actuelles sur l'imprimante :")
                hb = float(v.replace(",", "."))
                tok = self.se_connecter_bambu()
                h = dict(HEADERS_BASE, Authorization=f"Bearer {tok}")
                taches = requests.get(f"{API_TASKS}?limit=200", headers=h).json().get("hits", [])
                ids = [str(t["id"]) for t in taches if "id" in t]
                hist10 = [{"titre": t.get("title", "Piece"), "duree": t.get("costTime", 0)} for t in taches[:10]]
                self.data = {"secondes_totales": int(hb * 3600), "taches_comptees": ids, "historique_10": hist10, "maintenances": [dict(m, dernier=round(hb, 2)) for m in MAINT_DEFAUT]}
                self.sauvegarder_json(self.fichier_data, self.data)
                ok = self.sync_vers_externe()
                self.rafraichir_ui()
                self.set_statut(f"Initialise ! ({'Sync OK' if ok else 'Local'})", "#00AE42")
            else:
                self.rafraichir_ui()
                self.set_statut("Verification cloud Bambu...")
                tok = self.se_connecter_bambu()
                h = dict(HEADERS_BASE, Authorization=f"Bearer {tok}")
                rep_dev = requests.get(API_DEVICES, headers=h)
                if rep_dev.status_code == 200 and rep_dev.json().get("devices"):
                    d = rep_dev.json()["devices"][0]
                    Clock.schedule_once(lambda dt: setattr(self.lbl_titre, "text", f"BAMBU LAB {d.get('dev_product_name', 'P1S').upper()}"))
                rep = requests.get(f"{API_TASKS}?limit=100", headers=h)
                if rep.status_code == 401 and os.path.exists(self.fichier_token):
                    os.remove(self.fichier_token)
                    tok = self.se_connecter_bambu()
                    h["Authorization"] = f"Bearer {tok}"
                    rep = requests.get(f"{API_TASKS}?limit=100", headers=h)
                taches = rep.json().get("hits", [])
                ns, nb = 0, 0
                for t in taches:
                    tid = str(t.get("id", ""))
                    if tid and tid not in self.data["taches_comptees"]:
                        ns += t.get("costTime", 0)
                        self.data["taches_comptees"].append(tid)
                        nb += 1
                self.data["secondes_totales"] += ns
                if taches:
                    self.data["historique_10"] = [{"titre": t.get("title", "Piece"), "duree": t.get("costTime", 0)} for t in taches[:10]]
                self.sauvegarder_json(self.fichier_data, self.data)
                ok = self.sync_vers_externe()
                self.rafraichir_ui()
                s = "Sync OK" if ok else "Local"
                self.set_statut(f"+{nb} impression(s) (+{ns/3600:.2f} h) | {s}" if nb else f"A jour | {s}", "#00AE42")
        except Exception as e:
            self.set_statut(f"Erreur : {e}", "#FF5555")
        finally:
            Clock.schedule_once(lambda dt: setattr(self.btn_act, "disabled", False))

if __name__ == "__main__":
    SuiviBambuApp().run()
