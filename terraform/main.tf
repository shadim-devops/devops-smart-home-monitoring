terraform {
  required_version = ">= 1.0"

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }
}

provider "null" {}

resource "null_resource" "prepare_vps" {
  triggers = {
    server_ip = var.server_ip
  }

  connection {
    type        = "ssh"
    host        = var.server_ip
    user        = var.ssh_user
    private_key = file(pathexpand(var.ssh_private_key_path))
    host_key    = var.ssh_host_key
  }

  provisioner "remote-exec" {
    inline = [
      "sudo -n apt-get update -y",
      "sudo -n apt-get install -y curl wget git nano htop unzip ca-certificates nginx rclone",
      "if ! command -v docker >/dev/null 2>&1; then curl -fsSL https://get.docker.com | sudo -n sh; fi",
      "sudo -n mkdir -p /opt/devops-smart-home",
      "sudo -n systemctl enable nginx",
      "sudo -n systemctl restart nginx"
    ]
  }
}
