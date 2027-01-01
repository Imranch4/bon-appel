variable "region" {
  description = "Centre de données. Un abonnement étudiant n'en autorise que quelques-uns."
  type        = string
  default     = "francecentral"
}

variable "image" {
  description = "Image Docker de départ. Ensuite, GitHub Actions met en ligne chaque nouvelle version."
  type        = string
  default     = "ghcr.io/imranch4/bon-appel:main"
}

variable "depot_github" {
  description = "Début du nom que GitHub donne à ses robots pour ce dépôt, avec les numéros qui ne changent jamais."
  type        = string
  default     = "repo:Imranch4@185516869/bon-appel@1520826660"
}
