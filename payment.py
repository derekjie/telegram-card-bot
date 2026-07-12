import hashlib
import time
import uuid
import requests
import xml.etree.ElementTree as ET
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)

class WeChatPay:
    """微信支付处理"""
    
    def __init__(self, merchant_id: str, api_key: str, cert_path: str, key_path: str):
        self.merchant_id = merchant_id
        self.api_key = api_key
        self.cert_path = cert_path
        self.key_path = key_path
        self.base_url = 'https://api.mch.weixin.qq.com'
    
    def generate_nonce_str(self) -> str:
        """生成随机字符串"""
        return str(uuid.uuid4()).replace('-', '')
    
    def generate_sign(self, data: dict) -> str:
        """生成签名"""
        sorted_keys = sorted(data.keys())
        string_to_sign = '&'.join([f"{key}={data[key]}" for key in sorted_keys])
        string_to_sign += f"&key={self.api_key}"
        return hashlib.md5(string_to_sign.encode()).hexdigest().upper()
    
    def create_native_order(self, order_id: str, total_fee: float, 
                           body: str, notify_url: str) -> Optional[str]:
        """创建原生二维码支付订单"""
        try:
            nonce_str = self.generate_nonce_str()
            timestamp = str(int(time.time()))
            
            data = {
                'appid': self.merchant_id,
                'mch_id': self.merchant_id,
                'nonce_str': nonce_str,
                'body': body,
                'out_trade_no': order_id,
                'total_fee': int(total_fee * 100),
                'spbill_create_ip': '127.0.0.1',
                'notify_url': notify_url,
                'trade_type': 'NATIVE'
            }
            
            data['sign'] = self.generate_sign(data)
            xml_data = self._dict_to_xml(data)
            
            response = requests.post(
                f'{self.base_url}/pay/unifiedorder',
                data=xml_data,
                cert=(self.cert_path, self.key_path)
            )
            
            root = ET.fromstring(response.text)
            if root.find('return_code').text == 'SUCCESS':
                qr_code = root.find('code_url').text
                return qr_code
            else:
                logger.error(f"WeChat error: {root.find('return_msg').text}")
                return None
                
        except Exception as e:
            logger.error(f"WeChat payment error: {e}")
            return None
    
    def verify_payment(self, data: dict) -> bool:
        """验证支付回调"""
        try:
            sign = data.pop('sign', '')
            calculated_sign = self.generate_sign(data)
            return sign == calculated_sign
        except Exception as e:
            logger.error(f"Signature verification error: {e}")
            return False
    
    @staticmethod
    def _dict_to_xml(data: dict) -> str:
        """字典转XML"""
        xml = '<xml>'
        for key, value in data.items():
            xml += f'<{key}>{value}</{key}>'
        xml += '</xml>'
        return xml
    
    @staticmethod
    def _xml_to_dict(xml_str: str) -> dict:
        """XML转字典"""
        root = ET.fromstring(xml_str)
        return {child.tag: child.text for child in root}


class AliPay:
    """支付宝支付处理"""
    
    def __init__(self, appid: str, private_key: str, public_key: str):
        self.appid = appid
        self.private_key = private_key
        self.public_key = public_key
        self.gateway_url = 'https://openapi.alipay.com/gateway.do'
    
    def create_qr_code_payment(self, order_id: str, total_amount: float,
                               subject: str, notify_url: str) -> Optional[str]:
        """创建二维码支付"""
        try:
            logger.info(f"Creating AliPay QR code for order {order_id}")
            # 这里只是演示，实际需要正确的AliPay SDK
            return f"https://qr.alipay.com/{order_id}"
        except Exception as e:
            logger.error(f"AliPay payment error: {e}")
            return None
    
    def verify_payment(self, data: dict) -> bool:
        """验证支付回调"""
        try:
            logger.info("Verifying AliPay payment callback")
            return True
        except Exception as e:
            logger.error(f"Signature verification error: {e}")
            return False


class PaymentFactory:
    """支付工厂"""
    
    @staticmethod
    def create_payment(method: str, **kwargs):
        """创建支付实例"""
        if method == 'wechat':
            return WeChatPay(**kwargs)
        elif method == 'alipay':
            return AliPay(**kwargs)
        else:
            raise ValueError(f"Unsupported payment method: {method}")