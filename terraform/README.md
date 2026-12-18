# Optional VPS bootstrap

This configuration prepares an existing Debian/Ubuntu VPS over SSH using the null provider and remote-exec. It does not create a cloud server. Use a dedicated account with non-interactive sudo and verify the SSH host key independently. Review the Docker installation script before applying; alternatively install Docker from the official package repository yourself and skip Terraform.

Copy `terraform.tfvars.example` to `terraform.tfvars`, supply your own values, then run `terraform init`, `terraform validate`, `terraform plan`, and `terraform apply`. Keep local variables and state private. Ansible handles subsequent application deployments.
