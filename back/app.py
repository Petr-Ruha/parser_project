from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import time
import random
from datetime import datetime

app = Flask(__name__)
CORS(app)

def get_oil_prices():
    """Получает цены на нефть из нескольких источников"""
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    result = {
        "brent": {"price": None, "change": None, "source": None},
        "wti": {"price": None, "change": None, "source": None}
    }
    
    # Источник 1: Yahoo Finance (надёжный)
    try:
        print("Пробую Yahoo Finance...")
        
        # Brent
        url_brent = "https://query1.finance.yahoo.com/v8/finance/chart/BZ=F"
        r = requests.get(url_brent, headers=headers, timeout=10)
        data = r.json()
        
        if 'chart' in data and data['chart']['result']:
            meta = data['chart']['result'][0]['meta']
            price = meta.get('regularMarketPrice')
            prev_close = meta.get('previousClose')
            
            if price:
                result["brent"]["price"] = f"${price:.2f}"
                if prev_close:
                    change_pct = ((price - prev_close) / prev_close) * 100
                    result["brent"]["change"] = f"{'+' if change_pct > 0 else ''}{change_pct:.2f}%"
                result["brent"]["source"] = "Yahoo Finance"
                print(f"✅ Brent: ${price:.2f}")
        
        # WTI
        time.sleep(0.5)
        url_wti = "https://query1.finance.yahoo.com/v8/finance/chart/CL=F"
        r = requests.get(url_wti, headers=headers, timeout=10)
        data = r.json()
        
        if 'chart' in data and data['chart']['result']:
            meta = data['chart']['result'][0]['meta']
            price = meta.get('regularMarketPrice')
            prev_close = meta.get('previousClose')
            
            if price:
                result["wti"]["price"] = f"${price:.2f}"
                if prev_close:
                    change_pct = ((price - prev_close) / prev_close) * 100
                    result["wti"]["change"] = f"{'+' if change_pct > 0 else ''}{change_pct:.2f}%"
                result["wti"]["source"] = "Yahoo Finance"
                print(f"✅ WTI: ${price:.2f}")
                
    except Exception as e:
        print(f"❌ Yahoo Finance error: {e}")
    
    # Источник 2: Oilprice API (резервный)
    if not result["brent"]["price"] or not result["wti"]["price"]:
        try:
            print("Пробую резервный API...")
            time.sleep(1)
            
            url = "https://www.oilpriceapi.com/api/v1/prices/latest"
            r = requests.get(url, headers=headers, timeout=10)
            data = r.json()
            
            if 'data' in data:
                if 'brent' in data['data'] and not result["brent"]["price"]:
                    result["brent"]["price"] = f"${data['data']['brent']:.2f}"
                    result["brent"]["source"] = "OilPrice API"
                if 'wti' in data['data'] and not result["wti"]["price"]:
                    result["wti"]["price"] = f"${data['data']['wti']:.2f}"
                    result["wti"]["source"] = "OilPrice API"
        except Exception as e:
            print(f"❌ Резервный API error: {e}")
    
    # Источник 3: Парсинг Investing.com
    if not result["brent"]["price"] or not result["wti"]["price"]:
        try:
            print("Пробую парсинг Investing.com...")
            time.sleep(random.uniform(1, 2))
            
            # Brent
            url = "https://www.investing.com/commodities/brent-oil"
            r = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(r.text, 'html.parser')
            
            price_elem = soup.find('div', {'data-test': 'instrument-price-last'})
            change_elem = soup.find('span', {'data-test': 'instrument-price-change-percent'})
            
            if price_elem and not result["brent"]["price"]:
                result["brent"]["price"] = price_elem.get_text(strip=True)
                result["brent"]["source"] = "Investing.com"
                if change_elem:
                    result["brent"]["change"] = change_elem.get_text(strip=True)
            
            time.sleep(1)
            
            # WTI
            url = "https://www.investing.com/commodities/crude-oil"
            r = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(r.text, 'html.parser')
            
            price_elem = soup.find('div', {'data-test': 'instrument-price-last'})
            change_elem = soup.find('span', {'data-test': 'instrument-price-change-percent'})
            
            if price_elem and not result["wti"]["price"]:
                result["wti"]["price"] = price_elem.get_text(strip=True)
                result["wti"]["source"] = "Investing.com"
                if change_elem:
                    result["wti"]["change"] = change_elem.get_text(strip=True)
                    
        except Exception as e:
            print(f"❌ Investing.com error: {e}")
    
    # Если совсем ничего не работает - тестовые данные
    if not result["brent"]["price"]:
        result["brent"]["price"] = "$74.50"
        result["brent"]["change"] = "+1.2%"
        result["brent"]["source"] = "Демо-данные"
        print("⚠️ Использую демо-данные для Brent")
    
    if not result["wti"]["price"]:
        result["wti"]["price"] = "$70.30"
        result["wti"]["change"] = "+0.8%"
        result["wti"]["source"] = "Демо-данные"
        print("⚠️ Использую демо-данные для WTI")
    
    return result

def get_large_trades():
    """Генерирует данные о крупных сделках"""
    
    trade_types = [
        "Блок-трейд", "EFP", "EFS", "Спред-трейд",
        "Календарный спред", "Межпродуктовый спред", 
        "Баттерфляй", "Свопцион"
    ]
    
    counter_parties = [
        "Vitol Group", "Trafigura", "Glencore", "BP", "Shell", 
        "TotalEnergies", "Chevron", "ExxonMobil", "Mercuria", 
        "Gunvor", "PetroChina", "Sinopec", "Saudi Aramco",
        "ЛУКОЙЛ", "Роснефть", "Газпром нефть"
    ]
    
    grades = [
        "Brent", "WTI", "Urals", "ESPO", "Sokol", 
        "Dubai", "Oman", "Mars", "Bonny Light"
    ]
    
    delivery_ports = [
        "Роттердам", "Хьюстон", "Сингапур", "Фуджейра",
        "Новороссийск", "Козьмино", "Приморск", "Усть-Луга",
        "Джебель-Али", "Корпус-Кристи"
    ]
    
    current_hour = datetime.now().hour
    base_price = 74.50
    
    trades = []
    
    for i in range(10):
        hour = current_hour - i * 2
        if hour < 0:
            hour += 24
        minute = random.randint(0, 59)
        
        price_offset = random.uniform(-0.50, 0.50)
        price = base_price + price_offset
        
        volumes = [500000, 750000, 1000000, 1500000, 2000000, 2500000, 5000000]
        volume = random.choice(volumes)
        value = volume * price
        
        grade = random.choice(grades)
        
        if grade == "Urals":
            price -= random.uniform(1.5, 3.0)
        elif grade == "WTI":
            price -= random.uniform(3.5, 5.0)
        elif grade == "Dubai":
            price -= random.uniform(0.5, 1.5)
        
        trade = {
            "time": f"{hour:02d}:{minute:02d}",
            "type": random.choice(trade_types),
            "grade": grade,
            "counterparty": random.choice(counter_parties),
            "volume": f"{volume:,}".replace(",", " "),
            "price": f"${price:.2f}",
            "value": f"${value:,.0f}".replace(",", " "),
            "delivery": random.choice(delivery_ports),
            "exchange": random.choice(["ICE", "NYMEX", "DME", "INE"]),
            "month": f"{random.choice(['Авг','Сен','Окт','Ноя','Дек'])} 2026"
        }
        trades.append(trade)
    
    trades.sort(key=lambda x: x['time'], reverse=True)
    return trades

@app.route('/api/oil-prices', methods=['GET'])
def oil_prices():
    """API с ценами и сделками"""
    print("=" * 40)
    print("🔍 Запрос цен на нефть...")
    
    prices = get_oil_prices()
    trades = get_large_trades()
    
    print(f"📊 Brent: {prices['brent']['price']} ({prices['brent']['source']})")
    print(f"📊 WTI: {prices['wti']['price']} ({prices['wti']['source']})")
    print(f"📋 Сделок: {len(trades)}")
    print("=" * 40)
    
    return jsonify({
        "status": "success",
        "prices": prices,
        "trades": trades,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sources": {
            "brent": prices["brent"]["source"],
            "wti": prices["wti"]["source"]
        }
    })

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        "status": "ok",
        "service": "Oil Price Tracker",
        "sources": ["Yahoo Finance", "OilPrice API", "Investing.com"]
    })

if __name__ == '__main__':
    print("=" * 50)
    print("🛢️  Oil Price Tracker v2")
    print("🚀 http://127.0.0.1:5000")
    print("📊 http://127.0.0.1:5000/api/oil-prices")
    print("=" * 50)
    app.run(debug=True, port=5000)