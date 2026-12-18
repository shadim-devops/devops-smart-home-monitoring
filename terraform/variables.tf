variable "server_ip" {
  description = "Public IP address of the VPS server"
  type        = string
}

variable "ssh_user" {
  description = "SSH user for VPS access"
  type        = string
}

variable "ssh_private_key_path" {
  description = "Path to the SSH private key used by Terraform"
  type        = string
  default     = "~/.ssh/id_rsa"
}

variable "ssh_host_key" {
  description = "Verified SSH server public host key"
  type = string
}
