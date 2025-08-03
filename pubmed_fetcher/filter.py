"""
Module for filtering papers based on company affiliations.
"""
from typing import List, Dict, Any, Set, Tuple
import re
import logging

class CompanyAffiliationFilter:
    """Class to filter papers based on company affiliations."""
    
    # Keywords that typically indicate academic institutions
    ACADEMIC_KEYWORDS = {
        "university", "college", "institute", "school", "academy", "laboratory", 
        "hospital", "clinic", "medical center", "research center", "dept", 
        "department", "faculty", "campus", "foundation", "council", "association",
        "society", "ministry", "government", "county", "state", "city", "bureau",
        "agency", "authority", "network", "program", "project", "initiative",
        "consortium", "group", "team", "unit", "division", "center", "centre"
    }
    
    # Keywords that typically indicate pharmaceutical/biotech companies
    PHARMA_KEYWORDS = {
        "pharmaceutical", "pharma", "biotech", "biotechnology", "therapeutics",
        "bioscience", "biopharm", "biopharma", "genomics", "genetics"
    }
    
    # Company legal identifiers
    COMPANY_IDENTIFIERS = {
        "inc", "ltd", "llc", "corp", "corporation", "gmbh", "co", "company",
        "limited", "pte", "sa", "ag", "as", "ab", "oy", "nv", "spa", "kk"
    }
    
    # Known pharmaceutical/biotech companies (common ones)
    KNOWN_COMPANIES = {
        "pfizer", "merck", "novartis", "roche", "johnson & johnson", "janssen",
        "astrazeneca", "gsk", "glaxosmithkline", "bristol-myers squibb", "bms",
        "sanofi", "abbvie", "eli lilly", "amgen", "gilead", "biogen",
        "celgene", "regeneron", "vertex", "alexion", "alnylam", "moderna",
        "biontech", "curevac", "genentech", "novo nordisk", "takeda",
        "bayer", "boehringer ingelheim", "astellas", "daiichi sankyo",
        "otsuka", "teva", "mylan", "viatris", "fresenius", "hikma"
    }
    
    # Academic email domains
    ACADEMIC_EMAIL_DOMAINS = {
        "edu", "ac", "org", "gov", "health", "nhs", "hospital", "clinic"
    }
    
    def __init__(self, debug: bool = False):
        """
        Initialize the filter.
        
        Args:
            debug: Enable debug logging
        """
        self.logger = logging.getLogger(__name__)
        if debug:
            logging.basicConfig(level=logging.debug)
    
    def filter_papers(self, papers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter papers to include only those with at least one author from a 
        pharmaceutical/biotech company.
        
        Args:
            papers: List of paper details
            
        Returns:
            List of filtered papers with added company information
        """
        filtered_papers = []
        
        for paper in papers:
            non_academic_authors = []
            company_affiliations = []
            
            # Process each author's affiliation
            for i, affiliation in enumerate(paper.get("Affiliations", [])):
                is_academic, companies = self._analyze_affiliation(affiliation)
                
                if not is_academic and companies:
                    # This author is affiliated with a company
                    if i < len(paper.get("Authors", [])):
                        author_name = paper["Authors"][i]
                        non_academic_authors.append(author_name)
                    
                    company_affiliations.extend(companies)
            
            # Only include papers with at least one company-affiliated author
            if non_academic_authors:
                # Add the new fields to the paper
                paper["Non-academic Author(s)"] = non_academic_authors
                paper["Company Affiliation(s)"] = list(set(company_affiliations))  # Remove duplicates
                
                # Get corresponding author email (first one if multiple)
                corresponding_emails = paper.get("Corresponding Author Emails", [])
                paper["Corresponding Author Email"] = corresponding_emails[0] if corresponding_emails else ""
                
                filtered_papers.append(paper)
                self.logger.debug(f"Added paper: {paper['Title']}")
        
        return filtered_papers
    
    def _analyze_affiliation(self, affiliation: str) -> Tuple[bool, List[str]]:
        """
        Analyze an affiliation string to determine if it's academic or company.
        
        Args:
            affiliation: Affiliation string
            
        Returns:
            Tuple of (is_academic, list_of_companies)
        """
        if not affiliation:
            return True, []
        
        # Convert to lowercase for case-insensitive matching
        aff_lower = affiliation.lower()
        
        # Check for academic keywords
        has_academic_keyword = any(keyword in aff_lower for keyword in self.ACADEMIC_KEYWORDS)
        
        # Check for academic email domains
        has_academic_email = any(domain in aff_lower for domain in self.ACADEMIC_EMAIL_DOMAINS)
        
        # Check if it's just a geographic location
        if self._is_geographic_location(affiliation):
            return True, []
        
        # Check for known companies
        found_companies = []
        for company in self.KNOWN_COMPANIES:
            if company in aff_lower:
                found_companies.append(company)
        
        # Check for pharma/biotech keywords with company identifiers
        has_pharma_keyword = any(keyword in aff_lower for keyword in self.PHARMA_KEYWORDS)
        has_company_identifier = any(identifier in aff_lower for identifier in self.COMPANY_IDENTIFIERS)
        
        # Strong evidence of pharmaceutical company
        if found_companies:
            return False, found_companies
        
        # If it has academic indicators, consider it academic unless there's strong pharma evidence
        if has_academic_keyword or has_academic_email:
            # Only override if there's both pharma keyword AND company identifier
            if has_pharma_keyword and has_company_identifier:
                companies = self._extract_company_names(affiliation)
                return False, companies
            return True, []
        
        # If it has both pharma keywords and company identifiers, likely a company
        if has_pharma_keyword and has_company_identifier:
            companies = self._extract_company_names(affiliation)
            return False, companies
        
        # Default to academic if unclear
        return True, []
    
    def _is_geographic_location(self, affiliation: str) -> bool:
        """
        Check if the affiliation is just a geographic location.
        
        Args:
            affiliation: Affiliation string
            
        Returns:
            True if it appears to be just a geographic location
        """
        # Common geographic patterns
        geo_patterns = [
            r'^[a-z\s]+$',  # Only letters and spaces
            r'^[a-z\s]+,\s*[a-z\s]+$',  # City, Country pattern
            r'^[a-z\s]+,\s*[a-z]{2,3}$',  # City, State/Country code
            r'^[a-z\s]+,\s*[a-z\s]+,\s*[a-z\s]+$'  # City, State, Country
        ]
        
        # If it's very short and doesn't contain company indicators
        if len(affiliation.split()) <= 3 and not any(
            identifier in affiliation.lower() 
            for identifier in self.COMPANY_IDENTIFIERS
        ):
            return True
        
        # Check against patterns
        aff_lower = affiliation.lower()
        for pattern in geo_patterns:
            if re.match(pattern, aff_lower):
                return True
        
        return False
    
    def _extract_company_names(self, affiliation: str) -> List[str]:
        """
        Attempt to extract company names from an affiliation string.
        
        Args:
            affiliation: Affiliation string
            
        Returns:
            List of potential company names
        """
        companies = []
        
        # Split by common delimiters
        parts = re.split(r'[,;]', affiliation)
        
        for part in parts:
            part = part.strip()
            
            # Skip if it contains academic indicators
            if any(keyword in part.lower() for keyword in self.ACADEMIC_KEYWORDS):
                continue
            
            # Look for company patterns: [Name] [Identifier]
            # e.g., "Biotech Inc", "Pharma Ltd"
            company_pattern = r'([a-z0-9\s]+?)\s+(?:' + '|'.join(self.COMPANY_IDENTIFIERS) + r')\b'
            matches = re.findall(company_pattern, part.lower())
            
            if matches:
                for match in matches:
                    # Clean up the company name
                    company_name = match.strip().title()
                    # Only include if it has pharma keywords or is substantial enough
                    if (
                        any(keyword in company_name.lower() for keyword in self.PHARMA_KEYWORDS) or
                        len(company_name.split()) > 1
                    ):
                        companies.append(company_name)
        
        return companies