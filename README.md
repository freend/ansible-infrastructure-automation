# Server Configuration Automation (Ansible)

AWS EC2와 Google Compute Engine에서 사용하는 Linux 서버 초기 설정과 운영 에이전트 설치를 Ansible로 자동화합니다.

## 공개 범위

- AWS EC2 Dynamic Inventory 설정
- GCP Compute Engine Dynamic Inventory 설정
- AWS CloudWatch Agent 설치 및 syslog, auth, Docker 로그와 메모리·디스크 지표 설정
- AWS SSM Agent 설치 및 systemd/Snap 상태 확인
- GCP Ops Agent 설치 및 시스템·웹 서버·Tomcat·Docker 로그와 호스트 지표 설정
- Python, pip, `python3-apt` 설치와 Ubuntu/Debian APT·GPG 복구 작업
- GCP 인스턴스 목록을 읽어 Ansible 정적 Inventory를 갱신하는 Python 도구

AWS IAM Policy 관리 관련 Playbook은 공개 범위에서 제외했습니다. EC2 IAM instance profile을 조회·적용하는 보조 스크립트도 공개하지 않습니다.

Ansible `roles/` 디렉터리는 없습니다. 구현은 Playbook, Inventory 설정, Jinja2 템플릿, Python 스크립트로 구성됩니다.

## 디렉터리 구조

```text
.
├── aws/
│   ├── aws_ec2.yaml
│   ├── check_ssm_agent.yml
│   ├── install_cloudwatch_agent.yml
│   ├── install_ssm.yaml
│   └── amazon-cloudwatch-agent.json.j2
├── gcp/
│   ├── ansible_hosts.example.yml
│   ├── gcp_compute.yaml
│   ├── install_ops_agent.yml
│   ├── ops_agent_config.yaml.j2
│   └── update_inventory.py
├── inventories/
│   └── static.example.yml
├── configure_python.yml
├── fix_python_apt_gpg.yml
├── requirements.txt
└── requirements.yml
```

## 실행 전 준비

- Python 3, Ansible Core, SSH 접속 권한과 로컬 SSH 키
- `requirements.yml`에 명시한 `amazon.aws`, `community.general`, `google.cloud` 컬렉션
- `requirements.txt`의 Python 패키지
- AWS Dynamic Inventory 사용 시 AWS CLI 프로파일 또는 기본 자격 증명 체인
- GCP Dynamic Inventory 사용 시 Application Default Credentials

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ansible-galaxy collection install -r requirements.yml
```

인증정보, 서비스 계정 JSON, Vault 암호 파일, 실제 Inventory와 SSH 키를 저장소에 넣지 마세요. 인증은 로컬 클라우드 CLI 또는 저장소 외부의 파일을 통해 공급합니다.

## Inventory 설정

`inventories/static.example.yml`과 `gcp/ansible_hosts.example.yml`은 문서용 예제이며, IP는 문서용 예약 대역입니다. 실제 호스트 정보는 로컬 Inventory에 입력하세요. `inventories/local.yml`과 생성되는 `gcp/ansible_hosts.yml`은 `.gitignore` 대상입니다.

AWS 설정은 `aws/aws_ec2.yaml`을 사용합니다. AWS 프로파일을 설정하고 SSH 키 경로와 Name 태그 필터를 실제 환경에 맞춰 검토한 뒤 Inventory 결과를 조회하세요. Dynamic Inventory 조회는 AWS EC2 API를 호출합니다.

```bash
export AWS_PROFILE=<aws-profile>
ansible-inventory -i aws/aws_ec2.yaml --graph
```

GCP 설정은 `gcp/gcp_compute.yaml`의 `your-gcp-project-id` 예제 값을 사용할 프로젝트 ID로 바꾸고 인증을 구성합니다.

```bash
gcloud auth application-default login
ansible-inventory -i gcp/gcp_compute.yaml --graph
```

`gcp/update_inventory.py`는 `gcloud compute instances list` 결과를 읽어 `gcp/ansible_hosts.yml`을 갱신합니다. 이 생성 Inventory는 공개 대상에 포함하지 않습니다.

## Playbook 예시

정적 구문 검사는 다음처럼 실행할 수 있습니다.

```bash
ansible-playbook -i inventories/static.example.yml configure_python.yml --syntax-check
ansible-playbook -i inventories/static.example.yml aws/install_cloudwatch_agent.yml --syntax-check
ansible-playbook -i inventories/static.example.yml aws/install_ssm.yaml --syntax-check
ansible-playbook -i inventories/static.example.yml gcp/install_ops_agent.yml --syntax-check
```

실제 원격 호스트에 적용하는 명령 예시입니다. 실행 전 정확한 Inventory와 `--limit` 대상을 확인하세요. 이 Playbook들은 원격 서버를 변경합니다.

```bash
ansible-playbook -i aws/aws_ec2.yaml aws/install_cloudwatch_agent.yml --limit '<reviewed-host-or-group>'
ansible-playbook -i aws/aws_ec2.yaml aws/install_ssm.yaml --limit '<reviewed-host-or-group>'
ansible-playbook -i gcp/gcp_compute.yaml gcp/install_ops_agent.yml --limit '<reviewed-host-or-group>'
```

이 저장소를 준비하면서 AWS/GCP API 조회, SSH 연결, 실제 서버 설정 및 클라우드 리소스 변경은 실행하지 않았습니다.
