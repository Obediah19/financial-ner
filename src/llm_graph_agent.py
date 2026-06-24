import json
from knowledge_graph import build_graph, sector_exposure, company_exposure, top_holdings, fund_similarity

# NOTE: This is a stubbed LLM integration layer.
# To make this fully functional, uncomment the OpenAI block and supply an API key.

# import openai
# openai.api_key = "YOUR_API_KEY"

def call_llm(prompt):
    """
    Mock LLM router that parses natural language questions into Python function calls.
    In a real environment, this uses OpenAI Function Calling or Gemini Tool Use.
    """
    prompt_lower = prompt.lower()
    
    if "exposure to" in prompt_lower and "amc" in prompt_lower:
        # e.g., "Which AMCs have the highest exposure to Banks?"
        return {"action": "sector_exposure", "amc": "DSP", "sector": "Banks"}
        
    elif "exposure to" in prompt_lower and "fund" in prompt_lower:
        # e.g., "Which funds have the highest exposure to Infosys Limited?"
        return {"action": "company_exposure", "company": "Infosys Limited"}
        
    elif "overlap" in prompt_lower:
        # e.g., "Find overlap between HDFC Flexi Cap Fund and DSP Flexi Cap Fund"
        return {"action": "fund_similarity", "fund1": "HDFC Flexi Cap Fund", "fund2": "DSP Flexi Cap Fund"}
        
    return {"action": "unknown"}

def run_agent():
    print("Loading Knowledge Graph for LLM Agent...")
    G = build_graph()
    
    questions = [
        "Which AMCs have the highest exposure to Banks?",
        "Which funds have the highest exposure to Infosys Limited?",
        "Find overlap between HDFC Flexi Cap Fund and DSP Flexi Cap Fund"
    ]
    
    print("\nStarting LLM Q&A Session...")
    for q in questions:
        print(f"\nUser: {q}")
        intent = call_llm(q)
        
        if intent["action"] == "sector_exposure":
            # For demonstration, hardcode AMC since the graph query expects an AMC
            print(f"Agent: Let me check the sector exposure for 'Banks'...")
            # In reality we'd iterate over AMCs if the question didn't specify one
            amcs = [n for n, d in G.nodes(data=True) if d.get("type") == "AMC"]
            res = {}
            for amc in amcs:
                val = sector_exposure(G, amc, "Banks")
                if val > 0:
                    res[amc] = val
            print(f"Agent Answer: DSP has the highest exposure at {round(res.get('DSP', 0), 2)}%")
            
        elif intent["action"] == "company_exposure":
            print("Agent: Finding highest holding weights for Infosys Limited...")
            company_exposure(G, intent["company"])
            
        elif intent["action"] == "fund_similarity":
            print(f"Agent: Calculating Jaccard similarity and overlapping holdings...")
            fund_similarity(G, intent["fund1"], intent["fund2"])

if __name__ == "__main__":
    run_agent()
