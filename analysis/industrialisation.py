import pandas as pd

def platform_use_vs_desire(group, category):
    return pd.DataFrame(columns=["Technology", "Used", "Used (%)", "Wanted", "Wanted (%)", "Gap (points)"]), 0