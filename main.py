import pandas as pd
import math
def load_excel(path, sheet=None):
    return pd.read_excel(path, sheet_name=sheet)


def prepare_forces(df):
    # Extract N, Mz, My
    Name = df["Ονομα"]
    Comb = df["Συνδ"]
    N = df["N"]
    Mz = df["Mz"]
    My = df["My"]
    c1 = df["c1"]
    c2 = df["c2"]
    pos = df["pos"]
    axis = df["axis"]
    ssoil = df["ssoil"]
    
     df = df[df["N"] >= 0]#remove tension forces
         # Compute absolute max moment
    df["Mmax"] = df[["Mz", "My"]].abs().max(axis=1)
    return df

def split_by_element(df):
    
    groups = {name: group for name, group in df.groupby("Name")}
    return groups


def swap_c_values_per_element(df_group): # rotates column axis based on the moment direction
    df = df_group.copy()
    mask = df["axis"] == "c2"

    temp = df.loc[mask, "c1"].copy()
    df.loc[mask, "c1"] = df.loc[mask, "c2"]
    df.loc[mask, "c2"] = temp

    return df


def extract_properties(df2):
    h_slab = df2.loc[0, "h_slab"]
    c = df2.loc[0, "c"]
    bar_diam  = df2.loc[0, "bar_diam"]
    Asx = df2.loc[0, "Asx"]
    Asy = df2.loc[0, "Asy"]
    fck = df2.loc[0, "fck"]
    
    return h_slab, c, bar_diam, Asx, Asy, fck

# calculate geometric properties of slab
def slab_properties(h_slab, c, bar_diam, Asx, Asy):
    d = h_slab - c - bar_diam / 2
    rx = Asx*0.001/(1*d) # reinforcement ratio in x direction
    ry = Asy*0.001/(1*d) # reinforcement ratio in y direction
    ri = min (0.02, math.sqrt(rx*ry))
    fcd = 0.85 * fck / 1.5 # design compressive strength of concrete
    
    return d, rx, ry, ri, fcd
# calculate geometric properties based on the column postion and dimension
def geometric_properties(c1, c2, d,):
    if c1/c2 == 1:
        k=0.6
    elif c1/c2 == 2:
        k=0.7
    elif c1/c2 >= 3:
        k=0.8
    elif c1/c2 <=0.5:
        k=0.45
        
    W1 = c1**2/2 + c1*c2+4*c2*d+16*d**2+2*math.pi*d*c1 # για έλεγχο με Vrdmax
    # για έλεγχο με Vrdc
    Wa = 2*c1 + 2*c2 + 8*d 
    Wb = c2 + 2* c1 + 6*d
    Wc = c1 + c2 + 4*d

# calculate β for Vrdmax check β=1+ΚxMed/Ved x u1/W1
def beta_for_Vrdmax(K, Med, Ved, u1, W1):
    
    
  
        
        

