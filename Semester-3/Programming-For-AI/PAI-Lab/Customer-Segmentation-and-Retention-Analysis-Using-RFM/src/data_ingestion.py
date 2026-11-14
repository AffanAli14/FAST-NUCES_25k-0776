from pathlib import Path
import pandas as pd

def load_customers(path_file) :
    path = Path(path_file)
    
    if not path.is_file():
        raise FileNotFoundError(f"Customer dataset not found {path}")
    
    customers = pd.read_csv(path)
    
    return customers

def load_project_data(data_folder):
    folder = Path(data_folder)

    customers = pd.read_csv(folder / "customers.csv")
    orders = pd.read_csv(folder / "orders.csv")
    order_items = pd.read_csv(folder / "order_items.csv")
    products = pd.read_csv(folder / "products.csv")

    return {
        "customers": customers,
        "orders": orders,
        "order_items": order_items,
        "products": products
    }