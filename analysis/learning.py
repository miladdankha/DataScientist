import pandas as pd

YOUNG_GROUP = "18-24 years old"

def channels_by_age(group):
    return pd.DataFrame(columns=["Age group", "Channel", "Share (%)"]), 0, 0