import ipaddress


def parse_allowed_ips(value, name="ALLOWED_IPS"):
    if not value:
        return ()
    
    networks = []
    for entry in value.split(','):
        entry = entry.strip()
        if not entry:
            continue
        
        try:
            network = ipaddress.ip_network(entry, strict=True)
            networks.append(network)
        except ValueError as e:
            raise ValueError(f"Invalid {name} entry: '{entry}'") from e
    
    return tuple(networks)


def ip_allowed(client_ip, networks):
    if not networks:
        return True
    
    if client_ip is None:
        return False
        
    try:
        ip = ipaddress.ip_address(client_ip)
    except ValueError:
        return False
    
    for network in networks:
        if network.version == ip.version:
            if ip in network:
                return True
        elif ip.version == 6 and network.version == 4:
            # Check for IPv4-mapped IPv6 addresses
            if ip.ipv4_mapped and ip.ipv4_mapped in network:
                return True
    
    return False


def client_ip_from(direct_ip, forwarded_for, trusted_proxies):
    if not trusted_proxies or direct_ip is None:
        return direct_ip
        
    try:
        direct = ipaddress.ip_address(direct_ip)
    except ValueError:
        return direct_ip
    
    # Check if direct_ip is in any trusted proxy network
    is_trusted_proxy = False
    for network in trusted_proxies:
        if network.version == direct.version:
            if direct in network:
                is_trusted_proxy = True
                break
        elif direct.version == 6 and network.version == 4:
            # Check for IPv4-mapped IPv6 addresses
            if direct.ipv4_mapped and direct.ipv4_mapped in network:
                is_trusted_proxy = True
                break
    
    if not is_trusted_proxy:
        return direct_ip
    
    # Parse forwarded_for header
    if not forwarded_for:
        return direct_ip
        
    entries = [entry.strip() for entry in forwarded_for.split(',')]
    entries = [entry for entry in entries if entry]
    
    if not entries:
        return direct_ip
    
    # Walk from the right and find first non-trusted proxy
    for i in range(len(entries) - 1, -1, -1):
        try:
            ip = ipaddress.ip_address(entries[i])
        except ValueError:
            return None
            
        is_trusted = False
        for network in trusted_proxies:
            if network.version == ip.version:
                if ip in network:
                    is_trusted = True
                    break
            elif ip.version == 6 and network.version == 4:
                # Check for IPv4-mapped IPv6 addresses
                if ip.ipv4_mapped and ip.ipv4_mapped in network:
                    is_trusted = True
                    break
        
        if not is_trusted:
            return entries[i]
    
    # All entries are trusted proxies, return the leftmost one
    return entries[0]
