variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "asia-south1"
}

variable "gemini_model" {
  type        = string
  description = "The AI Studio model name, e.g. your flash-lite model."
}

variable "image" {
  type        = string
  default     = ""
  description = "The full image URL to deploy. Set it after the image is built (phase 2)."
}