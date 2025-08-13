#!/usr/bin/env python3
import os
import csv
import json
import glob
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

class FinancialDataHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/companies':
            self.send_companies()
        elif parsed_path.path == '/api/data':
            query = parse_qs(parsed_path.query)
            company = query.get('company', [None])[0]
            self.send_financial_data(company)
        else:
            super().do_GET()
    
    def send_companies(self):
        try:
            csv_files = glob.glob('Company/*.csv')
            companies = []
            
            for file_path in csv_files:
                filename = os.path.basename(file_path)
                company_name = os.path.splitext(filename)[0]
                companies.append({
                    'id': company_name.lower().replace(' ', '').replace('研究所', ''),
                    'name': company_name,
                    'file': filename
                })
            
            self.send_json_response(companies)
        except Exception as e:
            self.send_error(500, str(e))
    
    def send_financial_data(self, company):
        try:
            if not company:
                self.send_error(400, "Company parameter required")
                return
            
            csv_files = glob.glob('Company/*.csv')
            target_file = None
            
            for file_path in csv_files:
                filename = os.path.basename(file_path)
                if company.lower() in filename.lower():
                    target_file = file_path
                    break
            
            if not target_file:
                self.send_json_response({})
                return
            
            data = self.parse_csv_file(target_file)
            self.send_json_response(data)
            
        except Exception as e:
            self.send_error(500, str(e))
    
    def parse_csv_file(self, file_path):
        financial_data = {}
        
        with open(file_path, 'r', encoding='utf-8-sig') as file:
            content = file.read()
        
        lines = content.split('\n')
        current_section = ''
        section_data = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line in ['業績', '財務', 'CF', '配当']:
                if current_section and section_data:
                    financial_data[current_section] = section_data
                current_section = line
                section_data = []
            elif ',' in line:
                row = [cell.strip('"').strip() for cell in line.split(',')]
                section_data.append(row)
        
        if current_section and section_data:
            financial_data[current_section] = section_data
        
        return self.convert_to_financial_format(financial_data)
    
    def convert_to_financial_format(self, csv_data):
        converted = {}
        
        if '業績' in csv_data:
            for i, row in enumerate(csv_data['業績'][1:], 1):
                if not row[0] or '予想' in row[0]:
                    continue
                
                year = row[0]
                try:
                    converted[year] = {
                        'revenue': float(row[1]) / 100000000 if row[1] and row[1] != '-' else 0,
                        'operatingProfit': float(row[2]) / 100000000 if row[2] and row[2] != '-' else 0,
                        'ordinaryProfit': float(row[3]) / 100000000 if row[3] and row[3] != '-' else 0,
                        'netProfit': float(row[4]) / 100000000 if row[4] and row[4] != '-' else 0
                    }
                except (ValueError, IndexError):
                    continue
        
        if '財務' in csv_data:
            for i, row in enumerate(csv_data['財務'][1:], 1):
                if not row[0] or '予想' in row[0]:
                    continue
                
                year = row[0]
                if year in converted:
                    try:
                        assets = float(row[1]) / 100000000 if row[1] and row[1] != '-' else 0
                        equity = float(row[2]) / 100000000 if row[2] and row[2] != '-' else 0
                        converted[year].update({
                            'assets': assets,
                            'equity': equity,
                            'liabilities': assets - equity
                        })
                    except (ValueError, IndexError):
                        continue
        
        if 'CF' in csv_data:
            for i, row in enumerate(csv_data['CF'][1:], 1):
                if not row[0] or '予想' in row[0]:
                    continue
                
                year = row[0]
                if year in converted:
                    try:
                        converted[year].update({
                            'operatingCF': float(row[1]) / 100000000 if row[1] and row[1] != '-' else None,
                            'investingCF': float(row[2]) / 100000000 if row[2] and row[2] != '-' else None,
                            'financingCF': float(row[3]) / 100000000 if row[3] and row[3] != '-' else None
                        })
                    except (ValueError, IndexError):
                        continue
        
        return converted
    
    def send_json_response(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

if __name__ == '__main__':
    port = 8000
    server = HTTPServer(('localhost', port), FinancialDataHandler)
    print(f"サーバーを起動しました: http://localhost:{port}")
    print("main.htmlにアクセスしてください")
    server.serve_forever()