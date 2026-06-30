import streamlit as st
import json
import google.generativeai as genai
import knowledge_graph as kg
import networkx as nx

@st.cache_resource
def get_graph():
    graph_path = kg.BASE_DIR / "graph.pkl"
    if graph_path.exists():
        return kg.load_graph(graph_path)
    else:
        data = kg.load_jsons()
        G = kg.build_graph(data)
        kg.save_graph(G, graph_path)
        return G

def get_funds_holding_company(G, company_name, min_pct=0.0):
    target = kg.resolve_company_name(G, company_name)
    funds = []
    if target in G:
        for u, v, data in G.in_edges(target, data=True):
            if data.get("relation") == "holds" and data["percentage"] >= min_pct:
                funds.append((u, data["percentage"]))
    return sorted(funds, key=lambda x: x[1], reverse=True)
    
def get_sector_holdings_for_amc(G, sector, amc):
    holdings = []
    if amc in G and sector in G:
        for fund in G.successors(amc):
            for comp, _, d in G.in_edges(sector, data=True):
                if d.get("relation") == "in_sector":
                    if G.has_edge(fund, comp):
                        holdings.append((fund, comp, G[fund][comp]["percentage"]))
    return sorted(holdings, key=lambda x: x[2], reverse=True)

def classify_intent_with_llm(query, api_key):
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    prompt = f"""
You are an intent classifier for a financial knowledge graph.
Map the user query to one of these intents and return ONLY valid JSON:
1. "funds_holding_company": which funds hold a specific company. Extracts "company" (string) and "min_pct" (float, default 0.0).
2. "sector_holdings": holdings in a specific sector, usually constrained by AMC. Extracts "sector" (string) and "amc" (string).
3. "funds_holding_both": funds containing both company1 and company2. Extracts "company1" and "company2".
4. "common_companies": companies that appear across all AMCs.
5. "funds_in_multiple_sectors": funds that invest in both sector1 and sector2. Extracts "sector1" and "sector2".
6. "amc_diversification": which AMC has the most diversified portfolio.
7. "company_popularity": which company appears in the highest number of funds.
8. "sector_ranking": top sectors by total allocation.
9. "amc_comparison": compare two AMCs. Extracts "amc1" and "amc2".
10. "find_similar_funds": find funds similar to a target fund. Extracts "fund" (e.g. 'HDFC|HDFC Flexi Cap Fund').
11. "unknown": fallback.

User Query: "{query}"

Respond strictly with JSON, e.g.:
{{"intent": "funds_holding_both", "company1": "ICICI Bank", "company2": "HDFC Bank"}}
"""
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        if text.startswith("```json"):
            text = text.split("```json")[1].split("```")[0].strip()
        elif text.startswith("```"):
            text = text.split("```")[1].split("```")[0].strip()
        return json.loads(text)
    except Exception as e:
        return {"intent": "error", "message": str(e)}

def main():
    st.set_page_config(page_title="Financial Knowledge Graph Chat", page_icon="📈")
    st.title("📈 Financial KG Chat")
    
    G = get_graph()
    st.sidebar.success(f"Graph loaded: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    
    api_key = st.sidebar.text_input("Gemini API Key", type="password")
    
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! Please enter your Gemini API Key in the sidebar to enable natural language querying!"}
        ]
        
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    if prompt := st.chat_input("Ask about funds, AMCs, or companies..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
            
        if not api_key:
            response = "⚠️ Please provide a Gemini API Key in the sidebar."
        else:
            with st.spinner("Classifying intent & executing graph query..."):
                payload = classify_intent_with_llm(prompt, api_key)
                
            intent = payload.get("intent", "unknown")
            
            if intent == "funds_holding_company":
                company = payload.get("company", "")
                min_pct = payload.get("min_pct", 0.0)
                funds = get_funds_holding_company(G, company, min_pct)
                if funds:
                    response = f"**{len(funds)} funds** hold **{company.title()}** with >= {min_pct}%:\n\n"
                    for f, p in funds[:15]:
                        response += f"- {f} ({round(p, 2)}%)\n"
                else:
                    response = f"I couldn't find any funds holding {company.title()} at >= {min_pct}%."
                    
            elif intent == "sector_holdings":
                sector = payload.get("sector", "")
                amc = payload.get("amc", "").upper()
                holdings = get_sector_holdings_for_amc(G, sector, amc)
                if holdings:
                    response = f"Found **{len(holdings)} holdings** in the **{sector}** sector across **{amc}** funds:\n\n"
                    for fund, comp, pct in holdings[:15]:
                        response += f"- **{comp.title()}** in *{fund}* ({round(pct, 2)}%)\n"
                else:
                    response = f"I couldn't find any {sector} holdings in {amc} funds."
                    
            elif intent == "funds_holding_both":
                c1, c2 = payload.get("company1", ""), payload.get("company2", "")
                funds = kg.funds_holding_both(G, c1, c2)
                if funds:
                    response = f"**{len(funds)} funds** hold both {c1} and {c2}:\n\n" + "\n".join(f"- {f}" for f in funds[:15])
                else:
                    response = f"No funds hold both {c1} and {c2}."
                    
            elif intent == "common_companies":
                companies = kg.common_companies(G)
                if companies:
                    response = f"**{len(companies)} companies** appear across all AMCs:\n\n" + "\n".join(f"- {c}" for c in companies[:15])
                else:
                    response = "No companies appear across all AMCs."
                    
            elif intent == "funds_in_multiple_sectors":
                s1, s2 = payload.get("sector1", ""), payload.get("sector2", "")
                funds = kg.funds_in_multiple_sectors(G, s1, s2)
                if funds:
                    response = f"**{len(funds)} funds** invest in both {s1} and {s2}:\n\n" + "\n".join(f"- {f}" for f in funds[:15])
                else:
                    response = f"No funds invest in both {s1} and {s2}."
                    
            elif intent == "amc_diversification":
                div = kg.amc_diversification(G)
                if div:
                    response = f"AMCs ranked by sector diversification:\n\n" + "\n".join(f"- **{amc}**: {count} sectors" for amc, count in div[:10])
                else:
                    response = "No AMC data found."
                    
            elif intent == "company_popularity":
                pop = kg.company_popularity(G)
                if pop:
                    response = f"Top 10 companies by number of funds holding them:\n\n" + "\n".join(f"- **{c}**: {count} funds" for c, count in pop[:10])
                else:
                    response = "No company data found."
                    
            elif intent == "sector_ranking":
                ranks = kg.sector_ranking(G)
                if ranks:
                    response = f"Sectors ranked by total % allocation:\n\n" + "\n".join(f"- **{s}**: {round(val, 2)}%" for s, val in ranks[:10])
                else:
                    response = "No sector data found."
                    
            elif intent == "amc_comparison":
                amc1, amc2 = payload.get("amc1", "").upper(), payload.get("amc2", "").upper()
                sim = kg.amc_comparison(G, amc1, amc2)
                response = f"The portfolio similarity between **{amc1}** and **{amc2}** is **{round(sim*100, 2)}%**."
                
            elif intent == "find_similar_funds":
                fund = payload.get("fund", "")
                sims = kg.find_similar_funds(G, fund)
                if sims:
                    response = f"Funds most similar to **{fund}**:\n\n" + "\n".join(f"- {f} (Similarity: {round(val*100, 2)}%)" for f, val in sims)
                else:
                    response = f"Could not find similar funds for {fund}."
                    
            elif intent == "error":
                response = f"LLM Error: {payload.get('message')}"
            else:
                response = "I'm not sure how to answer that yet. Try asking about a specific company's holdings or sector exposure."
            
        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)

if __name__ == "__main__":
    main()

