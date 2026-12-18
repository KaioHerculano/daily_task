def mask_email(email: str) -> str:
    if not email or not isinstance(email, str):
        return "***"
    parts = email.split("@")
    if len(parts) != 2:
        return "***"
    local, domain = parts
    if not local or not domain:
        return "***"
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[:2] + "***" + local[-1]
    domain_parts = domain.split(".")
    if len(domain_parts) >= 2 and domain_parts[0]:
        name = domain_parts[0]
        tld = ".".join(domain_parts[1:])
        if len(name) <= 2:
            masked_domain = name[0] + "***"
        else:
            masked_domain = name[:2] + "***"
        masked_domain = f"{masked_domain}.{tld}"
    else:
        masked_domain = "***"
    return f"{masked_local}@{masked_domain}"
