import urllib.request
import urllib.parse
import re

def find_competitors(domain):
    query = urllib.parse.quote(f"competitors to {domain} site:crunchbase.com OR site:g2.com")
    req = urllib.request.Request(
        f"https://html.duckduckgo.com/html/?q={query}", 
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )
    try:
        html = urllib.request.urlopen(req).read().decode('utf-8')
        # Extract URLs
        urls = re.findall(r'href="//duckduckgo\.com/l/\?uddg=([^"&]+)', html)
        domains = []
        for url in urls:
            decoded = urllib.parse.unquote(url)
            # Try to extract the competitor's domain from crunchbase/g2 URL
            if "crunchbase.com/organization/" in decoded:
                comp = decoded.split("/organization/")[-1].split("?")[0]
                domains.append(f"{comp}.com")
            elif "g2.com/products/" in decoded:
                comp = decoded.split("/products/")[-1].split("/")[0]
                domains.append(f"{comp}.com")
        
        # Dedupe
        domains = list(dict.fromkeys(domains))
        return domains[:5]
    except Exception as e:
        print(f"Error: {e}")
        return []

print("Competitors for stripe.com:", find_competitors("stripe.com"))
