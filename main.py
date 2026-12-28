import json
import os
import socket
import threading
import time
import webbrowser
import flet as ft
import requests

DOMAINE_API = "https:" + "//" + "api." + "bambulab." + "com/v1/"
API_LOGIN = DOMAINE_API + "user-service/user/login"
API_CODE = DOMAINE_API + "user-service/user/sendemail/code"
API_TASKS = DOMAINE_API + "user-service/my/tasks"
API_DEVICES = DOMAINE_API + "iot-service/api/user/bind"

CLIENT_ID_MS = "b15665d9-eda6-4092-8539-0eec376afd59"
URL_MS_DEVICE = "https:" + "//" + "login." + "microsoftonline." + "com/consumers/oauth2/v2.0/devicecode"
URL_MS_TOKEN = "https:" + "//" + "login." + "microsoftonline." + "com/consumers/oauth2/v2.0/token"
URL_GRAPH_FILE = "https:" + "//" + "graph." + "microsoft." + "com/v1.0/me/drive/root:/SuiviP1S/compteur_p1s.json:/content"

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
def main(page: ft.Page):
    page.title = "Suivi Bambu Lab"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#121212"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO

    dossier = os.getenv("FLET_APP_STORAGE_DATA") or os.path.expanduser("~")
    os.makedirs(dossier, exist_ok=True)
    fichier_data = os.path.join(dossier, "compteur_p1s.json")
    fichier_token = os.path.join(dossier, "token_local.json")
    fichier_cloud = os.path.join(dossier, "cloud_auth.json")
    etat = {"data": None}

    lbl_titre = ft.Text("BAMBU LAB", size=20, weight=ft.FontWeight.BOLD, color="#00AE42")
    lbl_reseau = ft.Text("Recherche Wi-Fi local...", size=12, color="#888888")
    lbl_heures = ft.Text("-- h -- min", size=36, weight=ft.FontWeight.BOLD)
    lbl_dec = ft.Text("0.00 heures cumulees", size=13, color="#A0A0A0")
    lbl_statut = ft.Text("Initialisation...", size=12, color="#CCCCCC")

    col_maint = ft.Column(spacing=8)
    col_hist = ft.Column(spacing=6)

    def charger_json(p):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def sauvegarder_json(p, c):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=4)

    def obtenir_token_onedrive():
        c = charger_json(fichier_cloud)
        if not c or "refresh_token" not in c:
            return None
        if time.time() < c.get("expires_at", 0) - 60:
            return c["access_token"]
        rep = requests.post(URL_MS_TOKEN, data={
            "client_id": CLIENT_ID_MS,
            "grant_type": "refresh_token",
            "refresh_token": c["refresh_token"],
            "scope": "Files.ReadWrite offline_access"
        }).json()
        if "access_token" in rep:
            c["access_token"] = rep["access_token"]
            if "refresh_token" in rep:
                c["refresh_token"] = rep["refresh_token"]
            c["expires_at"] = time.time() + rep.get("expires_in", 3600)
            sauvegarder_json(fichier_cloud, c)
            return c["access_token"]
        return None

    def sync_depuis_cloud():
        tok = obtenir_token_onedrive()
        if not tok:
            return
        try:
            rep = requests.get(URL_GRAPH_FILE, headers={"Authorization": f"Bearer {tok}"})
            if rep.status_code == 200:
                sauvegarder_json(fichier_data, rep.json())
        except Exception:
            pass

    def sync_vers_cloud():
        tok = obtenir_token_onedrive()
        if not tok or not etat["data"]:
            return False
        try:
            rep = requests.put(
                URL_GRAPH_FILE,
                headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                data=json.dumps(etat["data"], indent=4).encode("utf-8")
            )
            return rep.status_code in (200, 201)
        except Exception:
            return False
def main(page: ft.Page):
    page.title = "Suivi Bambu Lab"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#121212"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO

    dossier = os.getenv("FLET_APP_STORAGE_DATA") or os.path.expanduser("~")
    os.makedirs(dossier, exist_ok=True)
    fichier_data = os.path.join(dossier, "compteur_p1s.json")
    fichier_token = os.path.join(dossier, "token_local.json")
    fichier_cloud = os.path.join(dossier, "cloud_auth.json")
    etat = {"data": None}

    lbl_titre = ft.Text("BAMBU LAB", size=20, weight=ft.FontWeight.BOLD, color="#00AE42")
    lbl_reseau = ft.Text("Recherche Wi-Fi local...", size=12, color="#888888")
    lbl_heures = ft.Text("-- h -- min", size=36, weight=ft.FontWeight.BOLD)
    lbl_dec = ft.Text("0.00 heures cumulees", size=13, color="#A0A0A0")
    lbl_statut = ft.Text("Initialisation...", size=12, color="#CCCCCC")

    col_maint = ft.Column(spacing=8)
    col_hist = ft.Column(spacing=6)

    def charger_json(p):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def sauvegarder_json(p, c):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=4)

    def obtenir_token_onedrive():
        c = charger_json(fichier_cloud)
        if not c or "refresh_token" not in c:
            return None
        if time.time() < c.get("expires_at", 0) - 60:
            return c["access_token"]
        rep = requests.post(URL_MS_TOKEN, data={
            "client_id": CLIENT_ID_MS,
            "grant_type": "refresh_token",
            "refresh_token": c["refresh_token"],
            "scope": "Files.ReadWrite offline_access"
        }).json()
        if "access_token" in rep:
            c["access_token"] = rep["access_token"]
            if "refresh_token" in rep:
                c["refresh_token"] = rep["refresh_token"]
            c["expires_at"] = time.time() + rep.get("expires_in", 3600)
            sauvegarder_json(fichier_cloud, c)
            return c["access_token"]
        return None

    def sync_depuis_cloud():
        tok = obtenir_token_onedrive()
        if not tok:
            return
        try:
            rep = requests.get(URL_GRAPH_FILE, headers={"Authorization": f"Bearer {tok}"})
            if rep.status_code == 200:
                sauvegarder_json(fichier_data, rep.json())
        except Exception:
            pass

    def sync_vers_cloud():
        tok = obtenir_token_onedrive()
        if not tok or not etat["data"]:
            return False
        try:
            rep = requests.put(
                URL_GRAPH_FILE,
                headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                data=json.dumps(etat["data"], indent=4).encode("utf-8")
            )
            return rep.status_code in (200, 201)
        except Exception:
            return False
    def rafraichir_ui():
        d = etat["data"]
        if not d:
            return
        th = d["secondes_totales"] / 3600
        lbl_heures.value = f"{int(th)} h {int((th % 1) * 60):02d} min"
        lbl_dec.value = f"{th:.2f} heures cumulees"
        if "maintenances" not in d:
            d["maintenances"] = [dict(m, dernier=round(th, 2)) for m in MAINT_DEFAUT]

        col_maint.controls.clear()
        for idx, m in enumerate(d["maintenances"]):
            ecoule = max(0.0, th - m["dernier"])
            seuil = m["seuil"]
            ratio = min(1.0, ecoule / seuil) if seuil > 0 else 1.0
            col = "#00AE42" if ratio < 0.8 else ("#FFA500" if ratio < 1.0 else "#FF4444")

            def valider(e, i=idx):
                etat["data"]["maintenances"][i]["dernier"] = round(etat["data"]["secondes_totales"] / 3600, 2)
                sauvegarder_json(fichier_data, etat["data"])
                ok = sync_vers_cloud()
                lbl_statut.value = f"Entretien valide ({'OneDrive OK' if ok else 'Local'})"
                rafraichir_ui()

            carte = ft.Container(
                bgcolor="#1E1E1E", padding=10, border_radius=10,
                content=ft.Column([
                    ft.Row([
                        ft.Text(m["nom"], size=13, weight=ft.FontWeight.BOLD, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(f"{int(ecoule)}/{seuil} h", size=12, color=col),
                        ft.Button("Fait", on_click=valider, bgcolor="#333333", color="white")
                    ]),
                    ft.ProgressBar(value=ratio, color=col, bgcolor="#333333")
                ])
            )
            col_maint.controls.append(carte)

        col_hist.controls.clear()
        for p in d.get("historique_10", []):
            dm = int(p.get("duree", 0) // 60)
            col_hist.controls.append(
                ft.Container(
                    bgcolor="#1E1E1E", padding=8, border_radius=8,
                    content=ft.Row([
                        ft.Text(p.get("titre", "Piece")[:28], size=12, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(f"{dm//60}h {dm%60:02d}m", size=12, weight=ft.FontWeight.BOLD, color="#00AE42")
                    ])
                )
            )
        page.update()

    def demander_saisie(titre, label_txt, masque=False):
        res = {"val": None}
        ev = threading.Event()
        champ = ft.TextField(label=label_txt, password=masque, can_reveal_password=masque)
        def ok(e):
            res["val"] = champ.value.strip() if champ.value else ""
            dlg.open = False
            page.update()
            ev.set()
        dlg = ft.AlertDialog(modal=True, title=ft.Text(titre), content=champ, actions=[ft.TextButton("Valider", on_click=ok)])
        page.overlay.append(dlg)
        dlg.open = True
        page.update()
        ev.wait()
        return res["val"]

    def se_connecter_bambu():
        td = charger_json(fichier_token)
        if td and "accessToken" in td:
            return td["accessToken"]
        email = demander_saisie("Connexion Bambu Lab", "E-mail Bambu Lab")
        pwd = demander_saisie("Connexion Bambu Lab", "Mot de passe", masque=True)
        rep = requests.post(API_LOGIN, headers=HEADERS_BASE, json={"account": email, "password": pwd, "apiError": ""}).json()
        if rep.get("loginType") == "verifyCode":
            requests.post(API_CODE, headers=HEADERS_BASE, json={"email": email, "type": "codeLogin"})
            code = demander_saisie("Verification", "Code a 6 chiffres recu par e-mail")
            rep = requests.post(API_LOGIN, headers=HEADERS_BASE, json={"account": email, "code": code}).json()
        token = rep.get("accessToken")
        if not token:
            raise Exception("Echec connexion Bambu Lab")
        sauvegarder_json(fichier_token, {"accessToken": token})
        return token

    def executer_synchro():
        try:
            lbl_statut.value = "Synchronisation..."
            lbl_statut.color = "#CCCCCC"
            page.update()
            ip = detecter_ip_bambu()
            lbl_reseau.value = f"IP locale : {ip}" if ip else "Hors Wi-Fi imprimante"
            sync_depuis_cloud()
            etat["data"] = charger_json(fichier_data)

            if etat["data"] is None:
                v = demander_saisie("Initialisation", "Heures actuelles sur l'imprimante")
                hb = float(v.replace(",", "."))
                tok = se_connecter_bambu()
                h = dict(HEADERS_BASE, Authorization=f"Bearer {tok}")
                taches = requests.get(f"{API_TASKS}?limit=200", headers=h).json().get("hits", [])
                ids = [str(t["id"]) for t in taches if "id" in t]
                hist10 = [{"titre": t.get("title", "Piece"), "duree": t.get("costTime", 0)} for t in taches[:10]]
                etat["data"] = {"secondes_totales": int(hb * 3600), "taches_comptees": ids, "historique_10": hist10, "maintenances": [dict(m, dernier=round(hb, 2)) for m in MAINT_DEFAUT]}
                sauvegarder_json(fichier_data, etat["data"])
                ok = sync_vers_cloud()
                lbl_statut.value = f"Initialise ! ({'OneDrive OK' if ok else 'Local'})"
                lbl_statut.color = "#00AE42"
                rafraichir_ui()
            else:
                rafraichir_ui()
                tok = se_connecter_bambu()
                h = dict(HEADERS_BASE, Authorization=f"Bearer {tok}")
                rep_dev = requests.get(API_DEVICES, headers=h)
                if rep_dev.status_code == 200 and rep_dev.json().get("devices"):
                    d = rep_dev.json()["devices"][0]
                    lbl_titre.value = f"BAMBU LAB {d.get('dev_product_name', 'P1S').upper()}"
                rep = requests.get(f"{API_TASKS}?limit=100", headers=h)
                if rep.status_code == 401 and os.path.exists(fichier_token):
                    os.remove(fichier_token)
                    tok = se_connecter_bambu()
                    h["Authorization"] = f"Bearer {tok}"
                    rep = requests.get(f"{API_TASKS}?limit=100", headers=h)
                taches = rep.json().get("hits", [])
                ns, nb = 0, 0
                for t in taches:
                    tid = str(t.get("id", ""))
                    if tid and tid not in etat["data"]["taches_comptees"]:
                        ns += t.get("costTime", 0)
                        etat["data"]["taches_comptees"].append(tid)
                        nb += 1
                etat["data"]["secondes_totales"] += ns
                if taches:
                    etat["data"]["historique_10"] = [{"titre": t.get("title", "Piece"), "duree": t.get("costTime", 0)} for t in taches[:10]]
                sauvegarder_json(fichier_data, etat["data"])
                ok = sync_vers_cloud()
                s = "OneDrive OK" if ok else "Local"
                lbl_statut.value = f"+{nb} impression(s) (+{ns/3600:.2f} h) | {s}" if nb else f"A jour | {s}"
                lbl_statut.color = "#00AE42"
                rafraichir_ui()
        except Exception as e:
            lbl_statut.value = f"Erreur : {e}"
            lbl_statut.color = "#FF5555"
            page.update()

    def clic_corriger(e):
        def t():
            act = etat["data"]["secondes_totales"] / 3600
            v = demander_saisie("Corriger", f"Actuel : {act:.2f} h - Nouveau total")
            if v:
                nh = float(v.replace(",", "."))
                etat["data"]["secondes_totales"] = int(nh * 3600)
                sauvegarder_json(fichier_data, etat["data"])
                ok = sync_vers_cloud()
                lbl_statut.value = f"Corrige a {nh:.2f} h ({'OneDrive OK' if ok else 'Local'})"
                rafraichir_ui()
        threading.Thread(target=t, daemon=True).start()

    def clic_onedrive(e):
        def t():
            try:
                rep = requests.post(URL_MS_DEVICE, data={"client_id": CLIENT_ID_MS, "scope": "Files.ReadWrite offline_access"}).json()
                code_user = rep.get("user_code")
                url_verif = rep.get("verification_uri", "https://microsoft.com")
                dev_code = rep.get("device_code")
                intervalle = rep.get("interval", 5)
                if not code_user:
                    lbl_statut.value = "Erreur demande code OneDrive"
                    page.update()
                    return
                page.set_clipboard(code_user)
                webbrowser.open(url_verif)
                lbl_statut.value = f"Code copie ({code_user}) : validez dans le navigateur..."
                lbl_statut.color = "#0078D4"
                page.update()
                for _ in range(36):
                    time.sleep(intervalle)
                    tok_rep = requests.post(URL_MS_TOKEN, data={
                        "client_id": CLIENT_ID_MS,
                        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                        "device_code": dev_code
                    }).json()
                    if "access_token" in tok_rep:
                        tok_rep["expires_at"] = time.time() + tok_rep.get("expires_in", 3600)
                        sauvegarder_json(fichier_cloud, tok_rep)
                        lbl_statut.value = "OneDrive lie avec succes !"
                        lbl_statut.color = "#00AE42"
                        executer_synchro()
                        return
                lbl_statut.value = "Delai depasse pour OneDrive"
                page.update()
            except Exception as ex:
                lbl_statut.value = f"Erreur OneDrive : {ex}"
                page.update()
        threading.Thread(target=t, daemon=True).start()
    page.add(
        ft.Column([
            lbl_titre, lbl_reseau,
            ft.Container(bgcolor="#1E1E1E", padding=16, border_radius=12, content=ft.Column([lbl_heures, lbl_dec], horizontal_alignment=ft.CrossAxisAlignment.CENTER)),
            lbl_statut,
            ft.Row([
                ft.Button("Actualiser", on_click=lambda e: threading.Thread(target=executer_synchro, daemon=True).start(), bgcolor="#00AE42", color="white"),
                ft.Button("Corriger", on_click=clic_corriger, bgcolor="#333333", color="white"),
                ft.Button("Lier OneDrive", on_click=clic_onedrive, bgcolor="#0078D4", color="white")
            ], alignment=ft.MainAxisAlignment.CENTER),
            ft.Text("MAINTENANCE", size=14, weight=ft.FontWeight.BOLD, color="#00AE42"),
            col_maint,
            ft.Text("10 DERNIERES PIECES", size=14, weight=ft.FontWeight.BOLD, color="#00AE42"),
            col_hist
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    )
    threading.Thread(target=executer_synchro, daemon=True).start()

ft.run(main)

    
