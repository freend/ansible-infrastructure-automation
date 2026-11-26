import subprocess
import json
import yaml
import os
from pathlib import Path

def main():
    inventory_path = Path(__file__).with_name('ansible_hosts.yml')

    # 1. gcloud compute instances list 실행 및 결과(JSON) 가져오기
    try:
        result = subprocess.run(
            ['gcloud', 'compute', 'instances', 'list', '--format=json'],
            capture_output=True, text=True, check=True
        )
        instances = json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"gcloud 명령어 실행 실패: {e.stderr}")
        return
    except json.JSONDecodeError:
        print("JSON 파싱 실패")
        return

    # 2. 기존 ansible_hosts.yml 읽기
    try:
        with open(inventory_path, 'r') as f:
            inventory = yaml.safe_load(f) or {}
    except FileNotFoundError:
        print(f"{inventory_path} 파일을 찾을 수 없습니다.")
        return

    # 3. 기존 등록된 IP 목록 추출
    existing_ips = set()
    children = inventory.get('all', {}).get('children', {})
    for group_name, group_data in children.items():
        if not group_data:
            continue
        hosts = group_data.get('hosts', {})
        if not hosts:
            continue
        for host_name, host_vars in hosts.items():
            ip = host_vars.get('ansible_host')
            if ip:
                existing_ips.add(ip)

    # 4. 비교 및 누락된 인스턴스 추가
    new_hosts_added = False
    for instance in instances:
        name = instance.get('name')
        
        # 내부 IP 추출 (networkInterfaces 배열의 첫 번째 항목에서 networkIP 확인)
        network_interfaces = instance.get('networkInterfaces', [])
        if not network_interfaces:
            continue
            
        internal_ip = network_interfaces[0].get('networkIP')
        
        if internal_ip and internal_ip not in existing_ips:
            # 이름에 따라 api 또는 web 그룹으로 분류, 특정 키워드가 없으면 new_instances 그룹에 할당
            if 'api' in name:
                group = 'api'
            elif 'web' in name:
                group = 'web'
            else:
                group = 'new_instances'
                
            print(f"새 인스턴스 발견: {name} ({internal_ip}) -> {group} 그룹에 추가")
            
            # 그룹 및 hosts 딕셔너리가 없으면 생성
            if group not in children:
                children[group] = {'hosts': {}}
            elif 'hosts' not in children[group] or children[group]['hosts'] is None:
                children[group]['hosts'] = {}
                
            children[group]['hosts'][name] = {
                'ansible_host': internal_ip,
                'ansible_ssh_private_key_file': '~/.ssh/example-key.pem'
            }
            existing_ips.add(internal_ip)
            new_hosts_added = True

    # 5. 변경사항이 있으면 파일에 다시 쓰기
    if new_hosts_added:
        with open(inventory_path, 'w') as f:
            yaml.dump(inventory, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        print("ansible_hosts.yml 파일이 성공적으로 업데이트되었습니다.")
    else:
        print("추가할 새로운 인스턴스가 없습니다.")

if __name__ == '__main__':
    main()
