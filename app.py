import time
import streamlit as st
from google import genai

st.set_page_config(page_title="ASME B31.3 Piping AI Advisor", page_icon="🔧", layout="wide")
st.title("🔧 ASME B31.3 Process Piping Thickness & AI Metallurgy Advisor")
st.write("Calculate minimum required wall thickness, verify ASME B36.10M schedules with 12.5% mill tolerance, and check refinery metallurgy/corrosion compliance.")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

# Standard ASME B36.10M Pipe Outer Diameters (mm) and Nominal Wall Thicknesses (mm)
asme_pipes = {
    '2" NPS (DN 50)':  {"od_mm": 60.3,  "schedules": {"Sch 40 (STD)": 3.91, "Sch 80 (XS)": 5.54, "Sch 160": 8.74}},
    '4" NPS (DN 100)': {"od_mm": 114.3, "schedules": {"Sch 40 (STD)": 6.02, "Sch 80 (XS)": 8.56, "Sch 160": 13.49}},
    '6" NPS (DN 150)': {"od_mm": 168.3, "schedules": {"Sch 40 (STD)": 7.11, "Sch 80 (XS)": 10.97, "Sch 160": 18.26}},
    '8" NPS (DN 200)': {"od_mm": 219.1, "schedules": {"Sch 20": 6.35, "Sch 40 (STD)": 8.18, "Sch 80 (XS)": 12.70, "Sch 160": 23.01}},
    '10" NPS (DN 250)':{"od_mm": 273.1, "schedules": {"Sch 20": 6.35, "Sch 40 (STD)": 9.27, "Sch 80 (XS)": 15.09, "Sch 160": 28.58}},
    '12" NPS (DN 300)':{"od_mm": 323.9, "schedules": {"Sch 20": 6.35, "Sch 40": 10.31, "Sch 80": 17.48, "Sch 160": 33.32}},
    '16" NPS (DN 400)':{"od_mm": 406.4, "schedules": {"Sch 20": 7.92, "Sch 40": 12.70, "Sch 80": 21.44, "Sch 160": 40.49}},
    '24" NPS (DN 600)':{"od_mm": 609.6, "schedules": {"Sch 20": 9.53, "Sch 40": 17.48, "Sch 80": 30.96, "Sch 160": 59.54}},
}

# Approximate ASME B31.3 Allowable Stress S (in Bar) at moderate vs high temperature

pipe_materials = {
    "API 5L Gr. B (Seamless PSL2 - Hydrocarbon Standard)": {"stress_low_temp": 1379, "stress_high_temp": 1150, "max_temp_c": 400},
    "ASTM A106 Gr. B (Seamless - Steam / Utility Standard)": {"stress_low_temp": 1379, "stress_high_temp": 1150, "max_temp_c": 425},
    "ASTM A335 P11 (1.25Cr - 0.5Mo Alloy Steel)": {"stress_low_temp": 1379, "stress_high_temp": 1290, "max_temp_c": 590},
    "ASTM A335 P22 (2.25Cr - 1Mo Alloy Steel)": {"stress_low_temp": 1379, "stress_high_temp": 1310, "max_temp_c": 600},
    "ASTM A312 TP316L (Austenitic Stainless Steel)": {"stress_low_temp": 1151, "stress_high_temp": 965, "max_temp_c": 650},
}

refinery_services = [
    "Sweet Hydrocarbon / General Process",
    "Sour Service / Wet H2S (NACE MR0175 / ISO 15156)",
    "High-Temp Sulfidic / VGO / Crude Transfer (> 260°C)",
    "High-Pressure Hydrogen Service (API RP 941 Nelson Curve)",
    "Amine / Caustic Treating Service (PWHT Required)",
    "High-Pressure Steam / Boiler Feed Water"
]

col1, col2 = st.columns(2)
with col1:
    nps_choice = st.selectbox("Select Nominal Pipe Size (NPS)", list(asme_pipes.keys()), index=3)
    material_choice = st.selectbox("Select Pipe Material Specification", list(pipe_materials.keys()))
    service_choice = st.selectbox("Select Refinery Fluid Service", refinery_services)
    
    design_pressure_bar = st.number_input("Design Pressure P (Bar g)", min_value=1.0, value=40.0, step=1.0)
    design_temp_c = st.number_input("Design Temperature T (°C)", min_value=-20.0, value=220.0, step=10.0)
    corrosion_mm = st.number_input("Corrosion Allowance CA (mm)", min_value=0.0, value=3.0, step=0.5)
    weld_joint_e = st.selectbox("Weld Joint Quality Factor (E)", [1.0, 0.85], index=0, help="1.00 for Seamless / 100% RT Welded, 0.85 for ERW")
    
    calc_btn = st.button("Calculate Wall Thickness & Verify Metallurgy", type="primary")

with col2:
    if calc_btn:
        pipe_data = asme_pipes[nps_choice]
        od_mm = pipe_data["od_mm"]
        mat_data = pipe_materials[material_choice]
        
        # Select allowable stress based on temperature & Y coefficient per ASME B31.3 Table 304.1.1
        allowable_stress = mat_data["stress_low_temp"] if design_temp_c <= 300 else mat_data["stress_high_temp"]
        y_coeff = 0.4 if design_temp_c <= 482 else 0.5
        
        # ASME B31.3 Eq. 3a: t = P*D / 2*(S*E*W + P*Y)
        pressure_design_t = (design_pressure_bar * od_mm) / (2.0 * ((allowable_stress * weld_joint_e * 1.0) + (design_pressure_bar * y_coeff)))
        t_min_mm = pressure_design_t + corrosion_mm
        req_nominal_mm = t_min_mm / 0.875  # Accounting for 12.5% ASTM mill under-tolerance

        st.subheader(f"Minimum Required Thickness (t_min): {t_min_mm:.2f} mm")
        st.success(f"**Minimum Nominal Wall Needed (after 12.5% mill tolerance): {req_nominal_mm:.2f} mm** *(OD = {od_mm} mm, S = {allowable_stress} Bar)*")

        # Evaluate all standard schedules for this pipe size
        st.markdown("### ASME B36.10M Schedule Verification:")
        selected_schedule = "Custom Heavy Wall (> Sch 160)"
        found_valid = False
        for sched_name, nom_t in pipe_data["schedules"].items():
            net_mill_t = nom_t * 0.875
            if net_mill_t >= t_min_mm:
                status = "✅ **PASS**"
                if not found_valid:
                    selected_schedule = f"{sched_name} ({nom_t} mm nominal)"
                    found_valid = True
            else:
                status = "❌ FAIL"
            st.markdown(f"- **{sched_name}**: Nominal = {nom_t:.2f} mm | After 12.5% Mill Tol. = **{net_mill_t:.2f} mm** → {status}")

        if design_temp_c > mat_data["max_temp_c"]:
            st.error(f"⚠️ **Temperature Alert:** {design_temp_c}°C exceeds typical safe service limit ({mat_data['max_temp_c']}°C) for {material_choice}!")

        prompt = f"""
        You are a senior refinery piping & materials/corrosion engineer.
        Pipe: {nps_choice} (OD={od_mm} mm) | Material: {material_choice}
        Service: {service_choice} | Design P: {design_pressure_bar} Bar | Design T: {design_temp_c}°C | CA: {corrosion_mm} mm
        Calculated t_min: {t_min_mm:.2f} mm | Minimum Passing Schedule: {selected_schedule}.
        FORMATTING RULE: Write in plain text ONLY. Do NOT use LaTeX, backslashes, or dollar signs ($) for math variables (write t_nom, t_min, and °C in plain text).
        In 3 concise bullet points, evaluate:
        1. Schedule & Mechanical Margin: Practical refinery suitability of {selected_schedule} at {design_pressure_bar} Bar.
        2. Metallurgy & Corrosion Suitability: Is {material_choice} safe for {service_choice} at {design_temp_c}°C? Flag any risks (e.g., High-Temp Sulfidic Corrosion above 260°C requiring Cr-Mo, HTHA Nelson Curve limits, NACE MR0175 hardness/PWHT, or Chloride SCC on SS316L).
        3. Fabrication & Inspection Watchouts: PWHT, NDE/Radiography, or flange rating (ASME B16.5 Class 300/600) notes.
        PMS CONVENTION RULE: Note that per major refinery PMS standards (such as EIL and Caltex), API 5L Gr. B Seamless (PSL2) is preferred for hydrocarbon and sour services due to stricter Carbon Equivalent (CE) and toughness controls, whereas ASTM A106 Gr. B is typically restricted to steam, condensate, and utility services. Flag this if A106 Gr. B is selected for hydrocarbon service.
        """

        with st.spinner("Consulting AI Piping & Metallurgy Specialist..."):
            for model_name in ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemma-4-31b-it"]:
                try:
                    ai_response = client.models.generate_content(model=model_name, contents=prompt)
                    clean_text = ai_response.text.replace("\\text{", "").replace("}", "").replace("$", "")
                    st.info(f"**AI Piping & Metallurgy Notes *(via {model_name})*:**\n\n{clean_text}")
                    break
                except Exception as e:
                    time.sleep(2)


st.divider()
st.caption("⚠️ **Disclaimer:** Preliminary sizing per ASME B31.3 Eq. 3a using generalized allowable stress values. Final pipe class selection must be verified against official ASME B31.3 Table A-1, project piping material specifications (PMS), and NACE/API standards.")
