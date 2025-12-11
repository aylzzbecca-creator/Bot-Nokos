import requests
import time
from config import API_BASE_URL, API_KEY

class JasaOTPClient:
    def __init__(self):
        self.base_url = API_BASE_URL
        self.api_key = API_KEY
    
    def check_balance(self):
        """Cek saldo API"""
        try:
            response = requests.get(f"{self.base_url}balance.php", params={
                'api_key': self.api_key
            })
            return response.json()
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_countries(self):
        """Dapatkan daftar negara"""
        try:
            response = requests.get(f"{self.base_url}negara.php")
            return response.json()
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_services(self, country_id):
        """Dapatkan layanan per negara"""
        try:
            response = requests.get(f"{self.base_url}layanan.php", params={
                'negara': country_id
            })
            return response.json()
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def create_order(self, country_id, service, operator='any'):
        """Buat pesanan baru"""
        try:
            response = requests.get(f"{self.base_url}order.php", params={
                'api_key': self.api_key,
                'negara': country_id,
                'layanan': service,
                'operator': operator
            }, timeout=30)
            return response.json()
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def check_otp(self, order_id):
        """Cek OTP untuk pesanan"""
        try:
            # Note: Endpoint SMS tidak lengkap di docs
            # Asumsi endpoint /sms.php
            response = requests.get(f"{self.base_url}sms.php", params={
                'api_key': self.api_key,
                'order_id': order_id
            }, timeout=10)
            return response.json()
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def cancel_order(self, order_id):
        """Batalkan pesanan"""
        try:
            response = requests.get(f"{self.base_url}cancel.php", params={
                'api_key': self.api_key,
                'id': order_id
            })
            return response.json()
        except Exception as e:
            return {'success': False, 'error': str(e)}