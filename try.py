# # corruption_dashboard.py
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from SPARQLWrapper import SPARQLWrapper, JSON
import requests

# ----------------------------
# Fuseki Client
# ----------------------------
class FusekiClient:
    def __init__(self, dataset_name="corruption"):
        self.dataset_name = dataset_name
        self.query_endpoint = f"http://localhost:3030/{dataset_name}/sparql"
        self.update_endpoint = f"http://localhost:3030/{dataset_name}/update"

    def run_select(self, sparql_query):
        sparql = SPARQLWrapper(self.query_endpoint)
        sparql.setReturnFormat(JSON)
        sparql.setQuery(sparql_query)
        results = sparql.query().convert()
        data = []
        for res in results["results"]["bindings"]:
            data.append({key: val["value"] for key, val in res.items()})
        return data

    def run_update(self, update_query):
        headers = {"Content-Type": "application/sparql-update"}
        res = requests.post(self.update_endpoint, data=update_query.encode("utf-8"), headers=headers)
        if res.status_code not in (200, 204):
            raise Exception(f"Update failed: {res.status_code} {res.text}")
        return "✅ Update successful!"

    def add_entity(self, entity_name, entity_type="Person", label=None):
        entity_uri = f"http://example.org/corruption_elite_pakistan_subset#{entity_name.replace(' ', '_')}"
        if label is None:
            label = entity_name
        query = f"""
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX ex: <http://example.org/corruption_elite_pakistan_subset#>

        INSERT DATA {{
            <{entity_uri}> rdf:type ex:{entity_type} ;
                            rdfs:label "{label}" .
        }}
        """
        return self.run_update(query)

# ----------------------------
# GUI App
# ----------------------------
class App:
    def __init__(self, root):
        self.root = root
        self.client = FusekiClient(dataset_name="corruption")
        self.root.title("Corruption Knowledge Dashboard")
        self.root.geometry("1000x700")
        self.root.configure(bg="#F3F4F6")

        self.setup_ui()

    def setup_ui(self):
        # ----------------------------
        # Sidebar
        # ----------------------------
        self.sidebar = tk.Frame(self.root, bg="#1F2937", width=200)
        self.sidebar.pack(side="left", fill="y")

        buttons = [
            ("Run Query", self.run_query),
            ("Add Entity", self.add_entity_window),
            ("People", lambda: self.show_sample_query("people")),
            ("Organizations", lambda: self.show_sample_query("orgs")),
            ("Relations", lambda: self.show_sample_query("relations"))
        ]
        for b in buttons:
            tk.Button(self.sidebar, text=b[0], bg="#F97316", fg="white", relief="flat",
                      padx=10, pady=5, command=b[1]).pack(pady=5, fill="x")

        # ----------------------------
        # Main panel
        # ----------------------------
        self.main = tk.Frame(self.root, bg="#F3F4F6")
        self.main.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        tk.Label(self.main, text="SPARQL Query", font=("Helvetica", 14, "bold"), bg="#F3F4F6").pack(anchor="w")
        self.query_box = scrolledtext.ScrolledText(self.main, height=6, font=("Consolas", 11))
        self.query_box.pack(fill="x", pady=5)

        tk.Button(self.main, text="Run Query", bg="#F97316", fg="white", padx=10, pady=5, command=self.run_query).pack(pady=5)

        # Table for results
        self.tree_frame = tk.Frame(self.main)
        self.tree_frame.pack(fill="both", expand=True, pady=10)
        self.tree = ttk.Treeview(self.tree_frame, show="headings")
        self.tree.pack(fill="both", expand=True, side="left")
        self.scroll_y = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=self.scroll_y.set)
        self.scroll_y.pack(side="right", fill="y")

    # ----------------------------
    # Run query
    # ----------------------------
    def run_query(self):
        sparql = self.query_box.get("1.0", tk.END).strip()
        if not sparql:
            messagebox.showwarning("Empty", "Please enter a SPARQL query.")
            return
        try:
            data = self.client.run_select(sparql)
            for item in self.tree.get_children():
                self.tree.delete(item)
            if data:
                cols = list(data[0].keys())
                self.tree["columns"] = cols
                for c in cols:
                    self.tree.heading(c, text=c, anchor="w")
                    self.tree.column(c, width=200)
                for row in data:
                    self.tree.insert("", "end", values=[row.get(c, "") for c in cols])
            else:
                messagebox.showinfo("Info", "Query executed successfully but returned no data.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ----------------------------
    # Add entity popup
    # ----------------------------
    def add_entity_window(self):
        win = tk.Toplevel(self.root)
        win.title("Add New Entity")
        win.geometry("400x320")
        win.resizable(False, False)
        win.configure(bg="#F3F4F6")

        tk.Label(win, text="Entity URI:", bg="#F3F4F6").pack(pady=5)
        uri = tk.Entry(win, width=40, bd=2, relief="sunken")
        uri.pack()
        tk.Label(win, text="Entity Type:", bg="#F3F4F6").pack(pady=5)
        typ = tk.Entry(win, width=40, bd=2, relief="sunken")
        typ.pack()
        tk.Label(win, text="Label:", bg="#F3F4F6").pack(pady=5)
        label = tk.Entry(win, width=40, bd=2, relief="sunken")
        label.pack()

        def submit():
            try:
                res = self.client.add_entity(uri.get(), typ.get(), label.get())
                messagebox.showinfo("Success", res)
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tk.Button(win, text="➕ Add Entity", command=submit, bg="#F97316", fg="white",
                  relief="flat", padx=10, pady=5).pack(pady=15)

    # ----------------------------
    # Sample queries
    # ----------------------------
    def show_sample_query(self, qtype):
        self.query_box.delete("1.0", tk.END)
        ns = "http://example.org/corruption_elite_pakistan_subset#"
        if qtype == "orgs":
            self.query_box.insert(tk.END, f"""PREFIX ex: <{ns}>
SELECT ?org ?label WHERE {{
  ?org a ex:Organization .
  OPTIONAL {{ ?org rdfs:label ?label }}
}} LIMIT 20""")
        elif qtype == "people":
            self.query_box.insert(tk.END, f"""PREFIX ex: <{ns}>
SELECT ?person ?label WHERE {{
  ?person a ex:Person .
  OPTIONAL {{ ?person rdfs:label ?label }}
}} LIMIT 20""")
        elif qtype == "relations":
            self.query_box.insert(tk.END, f"""PREFIX ex: <{ns}>
SELECT ?s ?p ?o WHERE {{
  ?s ?p ?o .
}} LIMIT 20""")

# ----------------------------
# Run the App
# ----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
