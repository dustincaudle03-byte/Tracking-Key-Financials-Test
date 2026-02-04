from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Get API key from environment variable (we'll set this in Railway)
ALPHA_VANTAGE_API_KEY = os.environ.get('ALPHA_VANTAGE_API_KEY', 'demo')

@app.route('/')
def home():
    return jsonify({
        'message': 'Financial Ratios API',
        'endpoints': {
            '/api/stock/<ticker>': 'Get financial data for a stock ticker'
        }
    })

@app.route('/api/stock/<ticker>')
def get_stock_data(ticker):
    """
    Fetch stock financial data from Alpha Vantage API
    """
    try:
        ticker = ticker.upper()
        
        # Fetch from Alpha Vantage
        url = f'https://www.alphavantage.co/query?function=OVERVIEW&symbol={ticker}&apikey={ALPHA_VANTAGE_API_KEY}'
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            return jsonify({'error': 'Failed to fetch data from API'}), 500
        
        data = response.json()
        
        # Check for API errors
        if 'Note' in data or 'Information' in data:
            return jsonify({
                'error': 'API rate limit reached. Please try again in a minute.',
                'details': data.get('Note') or data.get('Information')
            }), 429
        
        if 'Error Message' in data or not data.get('Symbol'):
            return jsonify({
                'error': f'Stock ticker "{ticker}" not found',
                'details': data.get('Error Message', 'Invalid ticker symbol')
            }), 404
        
        # Process and return the data
        processed_data = process_financial_data(data)
        return jsonify(processed_data)
        
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Request timeout. Please try again.'}), 504
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

def process_financial_data(data):
    """
    Process raw API data into a clean format
    """
    def safe_float(value):
        try:
            return float(value) if value and value != 'None' and value != '-' else None
        except (ValueError, TypeError):
            return None
    
    def safe_value(value):
        if not value or value == 'None' or value == '-':
            return 'N/A'
        return value
    
    # Calculate Free Cash Flow and FCF Yield
    operating_cash_flow = safe_float(data.get('OperatingCashflow'))
    capex = safe_float(data.get('CapitalExpenditures'))
    market_cap = safe_float(data.get('MarketCapitalization'))
    
    free_cash_flow = None
    fcf_yield = 'N/A'
    
    if operating_cash_flow and capex:
        free_cash_flow = operating_cash_flow - capex
        if market_cap and market_cap > 0:
            fcf_yield = f"{((free_cash_flow / market_cap) * 100):.2f}%"
    
    return {
        'ticker': data.get('Symbol', 'N/A'),
        'companyName': data.get('Name', 'N/A'),
        'pegRatio': safe_value(data.get('PEGRatio')),
        'peRatio': safe_value(data.get('PERatio')),
        'priceToBook': safe_value(data.get('PriceToBookRatio')),
        'debtToEquity': safe_value(data.get('DebtToEquityRatio')),
        'currentRatio': safe_value(data.get('CurrentRatio')),
        'returnOnEquity': safe_value(data.get('ReturnOnEquityTTM')),
        'profitMargin': safe_value(data.get('ProfitMargin')),
        'freeCashflow': f"${(free_cash_flow / 1e9):.2f}B" if free_cash_flow else 'N/A',
        'fcfYield': fcf_yield,
        'marketCap': f"${(market_cap / 1e9):.2f}B" if market_cap else 'N/A',
        'enterpriseValue': safe_value(data.get('EnterpriseValue')),
        'evToRevenue': safe_value(data.get('EVToRevenue')),
        'evToEbitda': safe_value(data.get('EVToEBITDA')),
        'sector': safe_value(data.get('Sector')),
        'industry': safe_value(data.get('Industry'))
    }

if __name__ == '__main__':
    # Railway will set the PORT environment variable
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
